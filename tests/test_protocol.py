"""Regression coverage for status decoding and TCP bridge framing."""

import asyncio
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import struct
import unittest

spec = spec_from_file_location(
    "protocol",
    Path(__file__).resolve().parents[1]
    / "custom_components" / "remeha_esplink" / "protocol.py",
)
protocol = module_from_spec(spec)
spec.loader.exec_module(protocol)

diagnostics_spec = spec_from_file_location(
    "diagnostics", Path(spec.origin).with_name("diagnostics.py")
)
diagnostics = module_from_spec(diagnostics_spec)
diagnostics_spec.loader.exec_module(diagnostics)


class DiagnosticTests(unittest.TestCase):
    def test_active_heating_with_temperature_limit(self):
        self.assertEqual(diagnostics.describe_diagnostic("status_code", 3, 3),
                         "Brander verwarmt de cv")
        phase = diagnostics.describe_diagnostic("substatus_code", 31, 3)
        self.assertIn("temperatuurverschil tussen aanvoer en retour", phase)

    def test_blocking_substatus_uses_blocking_table(self):
        self.assertEqual(diagnostics.describe_diagnostic("substatus_code", 14, 9, 14),
                         "Cv-waterdruk is te laag")
        self.assertNotEqual(diagnostics.describe_diagnostic("substatus_code", 14, 2, 14),
                            "Cv-waterdruk is te laag")
        self.assertEqual(diagnostics.describe_diagnostic("substatus_code", 60, 9, 2),
                         "Circulatiepomp draait nog even door")

    def test_unknown_unavailable_and_no_fault_are_distinct(self):
        self.assertEqual(diagnostics.describe_diagnostic("blocking_code", 255, 0),
                         "Geen actieve blokkering")
        self.assertEqual(diagnostics.describe_diagnostic("lockout_code", 99, 0),
                         "Onbekende storingscode E:99")
        self.assertIsNone(diagnostics.describe_diagnostic("lockout_code", None, 0))

def synthetic_frame():
    frame = bytearray(protocol.FRAME_SIZE)
    frame[:7] = protocol.HEADER
    for offset, value in {7: 4510, 9: 3810, 13: -32768, 25: 5500}.items():
        struct.pack_into("<h", frame, offset, value)
    frame[43] = 4
    frame[56] = 21
    frame[-3:-1] = protocol.crc16(frame[1:-3])
    frame[-1] = 3
    return bytes(frame)


SAMPLE = synthetic_frame()


class StatusTests(unittest.TestCase):
    def test_decoded_measurements(self):
        status = protocol.decode_status(SAMPLE)
        self.assertEqual(status["flow_temperature"], 45.1)
        self.assertEqual(status["return_temperature"], 38.1)
        self.assertEqual(status["pressure"], 2.1)
        self.assertEqual(status["outdoor_temperature"], None)
        self.assertEqual(status["dhw_setpoint"], 55)
        self.assertTrue(status["ch_demand"])
        self.assertFalse(status["burner"])
        self.assertFalse(status["flame_detected"])

    def test_corrupt_and_truncated_frames(self):
        corrupt = bytearray(SAMPLE)
        corrupt[20] ^= 1
        for invalid in (bytes(corrupt), SAMPLE[:-1], b"\x03" + SAMPLE[1:]):
            with self.subTest(frame=invalid), self.assertRaises(protocol.ProtocolError):
                protocol.decode_status(invalid)


class TransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_split_response(self):
        requests = []

        async def respond(reader, writer):
            try:
                requests.append(await reader.readexactly(10))
                writer.write(SAMPLE[:4])
                await writer.drain()
                await asyncio.sleep(0.01)
                writer.write(SAMPLE[4:])
                await writer.drain()
            finally:
                writer.close()
                await writer.wait_closed()

        async with await asyncio.start_server(respond, "127.0.0.1", 0) as server:
            host, port = server.sockets[0].getsockname()
            status = await protocol.read_status(host, port)
        self.assertEqual(requests, [protocol.REQUEST])
        self.assertEqual(status["temperature_difference"], 7)
