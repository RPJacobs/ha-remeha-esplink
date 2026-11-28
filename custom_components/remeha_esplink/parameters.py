"""Validated read and write of Calenta PCU-03 parameter pages."""

import asyncio

from .parameter_catalog import PAGE_SIZE, PARAMETERS, USER
from .protocol import ProtocolError, crc16

BLOCK_SIZE = 16
BLOCKS_PER_PAGE = PAGE_SIZE // BLOCK_SIZE
FIRST_BLOCK = 0x14


class WriteError(ProtocolError):
    """A write failed, with rollback either proved or uncertain."""

    def __init__(self, message, *, uncertain=False):
        super().__init__(message)
        self.uncertain = uncertain


def validate_changes(changes, level=USER):
    """Enforce the writable allowlist, selected level and raw bounds."""
    if not isinstance(changes, dict) or not changes:
        raise ValueError("Provide at least one parameter")
    for key, value in changes.items():
        parameter = PARAMETERS.get(key)
        if parameter is None or not parameter.write or parameter.page or parameter.level > level:
            raise ValueError(f"{key} is niet wijzigbaar op dit parameterniveau")
        minimum, maximum = parameter.limits or (0, len(parameter.choices) - 1)
        if type(value) is not int or not minimum <= value <= maximum:
            raise ValueError(f"{key} requires a whole number from {minimum} to {maximum}")


class ParameterPort:
    """Send one transaction at a time, using the proven ESP-Link transport."""

    def __init__(self, host, port):
        self.host = host
        self.port = port

    async def command(self, command, block, payload=b""):
        request = bytes((0xFE, 0, 5, 8 + len(payload), command, block)) + payload
        request = b"\x02" + request + crc16(request) + b"\x03"
        async with asyncio.timeout(3):
            reader, writer = await asyncio.open_connection(self.host, self.port)
            try:
                writer.write(request)
                await writer.drain()
                header = await reader.readexactly(7)
                if (
                    header[:4] != bytes((2, 0, 0xFE, 6))
                    or not 8 <= header[4] <= 24
                    or header[5:] != bytes((command, block))
                ):
                    raise ProtocolError("Unexpected parameter response header")
                frame = header + await reader.readexactly(header[4] - 5)
                if frame[-1] != 3 or crc16(frame[1:-3]) != frame[-3:-1]:
                    raise ProtocolError("Parameter frame checksum mismatch")
                return frame[7:-3]
            finally:
                writer.close()

    async def read_page(self, base=FIRST_BLOCK):
        """Read and validate all four blocks of a parameter page."""
        page = bytearray()
        for block in range(base, base + BLOCKS_PER_PAGE):
            data = await self.command(0x10, block)
            if len(data) != BLOCK_SIZE:
                raise ProtocolError("Unexpected parameter block size")
            page.extend(data)
            await asyncio.sleep(0.1)
        if crc16(page[:-2]) != page[-2:]:
            raise ProtocolError("Parameter page checksum mismatch")
        return bytes(page)

    async def write_page(self, page):
        """Write exactly four blocks of the first parameter page."""
        for index in range(BLOCKS_PER_PAGE):
            start = index * BLOCK_SIZE
            await self.command(0x11, FIRST_BLOCK + index, page[start : start + BLOCK_SIZE])
            await asyncio.sleep(0.12)

    async def verify(self, expected, reads):
        """Compare complete validated pages instead of individual bytes."""
        for _ in range(reads):
            await asyncio.sleep(0.2)
            if await self.read_page() != expected:
                raise ProtocolError("Parameter readback differs from expected page")

    async def change(self, changes, expected, level=USER):
        """Verify the baseline, apply the change and recover on failure."""
        validate_changes(changes, level)
        original = await self.read_page()
        await self.verify(original, 1)
        if not (20 <= original[0] <= 90 and 40 <= original[1] <= 65):
            raise WriteError("The current page does not match the supported Calenta profile")
        target = bytearray(original)
        for key, value in changes.items():
            parameter = PARAMETERS[key]
            if expected.get(key) != parameter.raw(original):
                raise WriteError(f"{key} changed since it was displayed; refresh first")
            target[parameter.offset] = value & 0xFF
        if changes.keys() & {"P28", "P29"}:
            minimum = PARAMETERS["P28"].raw(target)
            maximum = PARAMETERS["P29"].raw(target)
            if not 2 <= minimum <= maximum <= 10:
                raise WriteError("De minimale pompsnelheid moet lager dan of gelijk aan de maximale zijn")
        target[-2:] = crc16(target[:-2])
        if target == original:
            return original
        attempted = False
        try:
            await self.command(0x08, 0x0C)
            await asyncio.sleep(0.2)
            attempted = True
            await self.write_page(target)
            await self.verify(target, 2)
            await self.command(0x1F, 0x0C)
            await self.verify(target, 1)
        except Exception as error:
            try:
                if attempted:
                    await self.command(0x08, 0x0C)
                    await self.write_page(original)
                    await self.verify(original, 2)
            except Exception as restore_error:
                raise WriteError("Could not verify recovery; further writes disabled", uncertain=True) from restore_error
            finally:
                try:
                    await self.command(0x1F, 0x0C)
                except Exception as exit_error:
                    raise WriteError("Could not verify service exit; further writes disabled", uncertain=True) from exit_error
            if attempted:
                try:
                    await self.verify(original, 1)
                except Exception as verify_error:
                    raise WriteError("Could not verify restored page; further writes disabled", uncertain=True) from verify_error
            raise WriteError("Write not applied; configuration unchanged or restored") from error
        return bytes(target)
