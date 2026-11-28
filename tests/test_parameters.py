"""Exercise the write transaction against an in-memory boiler."""

import asyncio
from importlib import import_module
from pathlib import Path
import sys
import types
import unittest

package = types.ModuleType("remeha_protocol_test")
package.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components" / "remeha_esplink")]
sys.modules[package.__name__] = package
parameters = import_module(f"{package.__name__}.parameters")
protocol = import_module(f"{package.__name__}.protocol")


class SimulatedBoiler(parameters.ParameterPort):
    def __init__(self):
        self.page = bytearray(64)
        self.page[:2] = bytes((70, 55))
        self.page[-2:] = protocol.crc16(self.page[:-2])
        self.original = bytes(self.page)
        self.history = []
        self.fail_next_write = False
        self.fail_every_exit = False

    async def read_page(self, base=parameters.FIRST_BLOCK):
        return bytes(self.page)

    async def command(self, command, block, payload=b""):
        self.history.append((command, block))
        if command == 0x1F and self.fail_every_exit:
            raise protocol.ProtocolError("simulated service exit failure")

    async def write_page(self, page):
        self.page[:] = page
        if self.fail_next_write:
            self.fail_next_write = False
            raise protocol.ProtocolError("simulated dropped write acknowledgment")


class ParameterTests(unittest.IsolatedAsyncioTestCase):
    async def test_change_only_requested_byte_and_crc(self):
        boiler = SimulatedBoiler()
        result = await boiler.change({"P1": 60}, {"P1": 70})
        self.assertEqual(result[0], 60)
        self.assertEqual(result[1:-2], boiler.original[1:-2])
        self.assertEqual(result[-2:], protocol.crc16(result[:-2]))
        self.assertEqual(boiler.history, [(0x08, 0x0C), (0x1F, 0x0C)])

    async def test_stale_and_unknown_parameter_do_not_enter_service(self):
        boiler = SimulatedBoiler()
        with self.assertRaises(parameters.WriteError):
            await boiler.change({"P1": 60}, {"P1": 65})
        for invalid in ({"P17": 35}, {"P2": 55}, {"P1": 60.5}, {"P1": True}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                await boiler.change(invalid, {})
        self.assertFalse(boiler.history)

    async def test_restore_after_dropped_ack(self):
        boiler = SimulatedBoiler()
        boiler.fail_next_write = True
        with self.assertRaises(parameters.WriteError) as exc:
            await boiler.change({"P1": 60}, {"P1": 70})
        self.assertFalse(exc.exception.uncertain)
        self.assertEqual(boiler.page, boiler.original)

    async def test_service_exit_failure_is_uncertain(self):
        boiler = SimulatedBoiler()
        boiler.fail_every_exit = True
        with self.assertRaises(parameters.WriteError) as exc:
            await boiler.change({"P1": 60}, {"P1": 70})
        self.assertTrue(exc.exception.uncertain)
        self.assertEqual(boiler.page, boiler.original)

    async def test_parameter_transport_validates_split_frame(self):
        requests = []

        async def respond(reader, writer):
            try:
                requests.append(await reader.readexactly(10))
                body = bytes((0, 0xFE, 6, 24, 0x10, 0x14)) + bytes(range(16))
                reply = b"\x02" + body + protocol.crc16(body) + b"\x03"
                for chunk in (reply[:6], reply[6:]):
                    writer.write(chunk)
                    await writer.drain()
                    await asyncio.sleep(0)
            finally:
                writer.close()
                await writer.wait_closed()

        async with await asyncio.start_server(respond, "127.0.0.1", 0) as server:
            host, port = server.sockets[0].getsockname()
            result = await parameters.ParameterPort(host, port).command(0x10, 0x14)
        self.assertEqual(result, bytes(range(16)))
        self.assertEqual(requests[0][5:7], b"\x10\x14")
