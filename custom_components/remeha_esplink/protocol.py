"""Read-only Calenta 40L status protocol over a transparent ESP-Link socket."""

import asyncio
import struct
from typing import Any

REQUEST = bytes.fromhex("02 FE 01 05 08 02 01 69 AB 03")
HEADER = bytes.fromhex("02 01 FE 06 48 02 01")
FRAME_SIZE = 74


class ProtocolError(Exception):
    """The response is not a valid Calenta status frame."""


def crc16(data: bytes) -> bytes:
    """Return the Modbus CRC in wire byte order."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ (0xA001 if crc & 1 else 0)
    return crc.to_bytes(2, "little")


def decode_status(frame: bytes) -> dict[str, Any]:
    """Validate the address, message type and checksum before decoding."""
    if len(frame) != FRAME_SIZE or not frame.startswith(HEADER) or frame[-1] != 3:
        raise ProtocolError("Unexpected Calenta status frame")
    if crc16(frame[1:-3]) != frame[-3:-1]:
        raise ProtocolError("Invalid status frame checksum")

    def temperature(offset: int, *unavailable: int) -> float | None:
        (raw,) = struct.unpack_from("<h", frame, offset)
        return None if raw in (-32768, *unavailable) else raw / 100

    flow = temperature(7)
    return_temperature = temperature(9)
    return {
        "flow_temperature": flow,
        "return_temperature": return_temperature,
        "temperature_difference": round(flow - return_temperature, 2)
        if flow is not None and return_temperature is not None
        else None,
        "dhw_inlet_temperature": temperature(11),
        "outdoor_temperature": temperature(13),
        "cylinder_temperature": temperature(15, -3200),
        "boiler_temperature": temperature(19),
        "room_temperature": temperature(21),
        "ch_setpoint": temperature(23),
        "dhw_setpoint": temperature(25),
        "room_setpoint": temperature(27),
        "fan_setpoint": struct.unpack_from("<H", frame, 29)[0],
        "fan_speed": struct.unpack_from("<H", frame, 31)[0],
        "ionisation_current": frame[33] / 10,
        "internal_setpoint": temperature(34),
        "available_power": frame[36],
        "pump_speed": frame[37],
        "burner_power": frame[40],
        "ch_demand": bool(frame[43] & 0x04),
        "dhw_demand": bool(frame[43] & 0x80),
        "burner": frame[47] in (3, 4),
        "flame_detected": bool(frame[44] & 0x04),
        "three_way_valve": "dhw" if frame[45] & 0x08 else "ch",
        "status_code": frame[47],
        "lockout_code": frame[48],
        "blocking_code": frame[49],
        "substatus_code": frame[50],
        "pressure": frame[56] / 10,
        "control_temperature": temperature(58),
        "dhw_flow_rate": struct.unpack_from("<H", frame, 60)[0] / 100,
        "solar_temperature": temperature(63),
    }


async def read_status(host: str, port: int) -> dict[str, Any]:
    """Poll the boiler directly over the raw ESP-Link TCP bridge."""
    async with asyncio.timeout(4):
        reader, writer = await asyncio.open_connection(host, port)
        try:
            writer.write(REQUEST)
            await writer.drain()
            header = await reader.readexactly(len(HEADER))
            if header != HEADER:
                raise ProtocolError("Unexpected Calenta response header")
            payload = await reader.readexactly(FRAME_SIZE - len(HEADER))
            return decode_status(header + payload)
        finally:
            writer.close()
