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
catalog = import_module(f"{package.__name__}.parameter_catalog")


class SimulatedBoiler(parameters.ParameterPort):
    def __init__(self):
        self.page = bytearray(64)
        self.page[:2] = bytes((70, 55))
        self.page[-2:] = protocol.crc16(self.page[:-2])
        self.original = bytes(self.page)
        self.second_page = bytearray(64)
        self.second_page[9:12] = bytes((60, 3, 10))
        self.second_page[-2:] = protocol.crc16(self.second_page[:-2])
        self.written_bases = []
        self.history = []
        self.fail_next_write = False
        self.fail_every_exit = False

    async def read_page(self, base=parameters.FIRST_BLOCK):
        return bytes(self.second_page if base == parameters.SECOND_BLOCK else self.page)

    async def command(self, command, block, payload=b""):
        self.history.append((command, block))
        if command == 0x1F and self.fail_every_exit:
            raise protocol.ProtocolError("simulated service exit failure")

    async def write_page(self, page, base=parameters.FIRST_BLOCK):
        self.written_bases.append(base)
        destination = self.second_page if base == parameters.SECOND_BLOCK else self.page
        destination[:] = page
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

    async def test_installation_level_and_signed_parameter(self):
        boiler = SimulatedBoiler()
        with self.assertRaises(ValueError):
            await boiler.change({"P27": -10}, {"P27": 0})
        updated = await boiler.change({"P27": -10}, {"P27": 0}, catalog.INSTALLER)
        self.assertEqual(updated[26], 246)
        self.assertEqual(catalog.PARAMETERS["P27"].raw(updated), -10)

    async def test_user_choice_and_pump_order(self):
        boiler = SimulatedBoiler()
        await boiler.change({"P8": 1}, {"P8": 0})
        self.assertEqual(boiler.page[7], 1)
        boiler.history.clear()
        with self.assertRaises(parameters.WriteError):
            await boiler.change({"P28": 3, "P29": 2}, {"P28": 0, "P29": 0}, catalog.INSTALLER)
        self.assertFalse(boiler.history)

    async def test_protected_parameters_are_read_only_even_at_specialist_level(self):
        boiler = SimulatedBoiler()
        for key in ("P17", "P36", "P65", "P108"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                await boiler.change({key: 1}, {key: 0}, catalog.SPECIALIST)
        self.assertFalse(boiler.history)

    def test_catalog_never_uses_crc_bytes_as_parameters(self):
        for key, parameter in catalog.PARAMETERS.items():
            self.assertLess(parameter.offset % catalog.PAGE_SIZE, catalog.PAGE_SIZE - 2, key)
        second_page = bytes([42] * catalog.PAGE_SIZE)
        self.assertEqual(catalog.PARAMETERS["P74"].raw(second_page), 42)
        self.assertEqual(catalog.parameter_level({}), catalog.USER)
        self.assertEqual(catalog.parameter_level({"parameter_level": "Fabriek"}), catalog.SPECIALIST)

    def test_additional_operating_parameters_enforce_bounds_and_level(self):
        for key, level, page, low, high in (
            ("P32", catalog.INSTALLER, 0, 0, 20),
            ("P33", catalog.INSTALLER, 0, 2, 15),
            ("P73", catalog.SPECIALIST, 1, 1, 10),
            ("P94", catalog.SPECIALIST, 1, 1, 99),
        ):
            with self.subTest(key=key):
                self.assertEqual(parameters.validate_changes({key: low}, level), page)
                self.assertEqual(parameters.validate_changes({key: high}, level), page)
                for value, invalid_level in ((low - 1, level), (high + 1, level), (low, level - 1)):
                    with self.assertRaises(ValueError):
                        parameters.validate_changes({key: value}, invalid_level)

    async def test_specialist_write_and_recovery_target_only_the_second_page(self):
        boiler = SimulatedBoiler()
        with self.assertRaises(ValueError):
            await boiler.change({"P74": 70}, {"P74": 60}, catalog.INSTALLER)
        with self.assertRaises(ValueError):
            await boiler.change({"P7": 2, "P74": 70}, {"P7": 1, "P74": 60}, catalog.SPECIALIST)
        with self.assertRaises(parameters.WriteError):
            await boiler.change({"P75": 11}, {"P75": 3}, catalog.SPECIALIST)
        self.assertFalse(boiler.history)

        updated = await boiler.change({"P74": 70}, {"P74": 60}, catalog.SPECIALIST)
        self.assertEqual(updated[9], 70)
        self.assertEqual(updated[-2:], protocol.crc16(updated[:-2]))
        boiler.fail_next_write = True
        with self.assertRaises(parameters.WriteError):
            await boiler.change({"P74": 80}, {"P74": 70}, catalog.SPECIALIST)
        self.assertEqual(bytes(boiler.second_page), updated)
        self.assertEqual(bytes(boiler.page), boiler.original)
        self.assertEqual(boiler.written_bases, [parameters.SECOND_BLOCK] * 3)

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


class NumberWriteBufferTests(unittest.IsolatedAsyncioTestCase):
    async def test_quiet_period_starts_again_after_the_last_click(self):
        loop = asyncio.get_running_loop()
        writes = []

        async def write(value):
            writes.append((value, loop.time()))

        buffer = parameters.NumberWriteBuffer(write, asyncio.create_task, delay=0.1)
        first = asyncio.create_task(buffer.set_value(3))
        await asyncio.sleep(0.03)
        second = asyncio.create_task(buffer.set_value(4))
        await asyncio.sleep(0)
        last_click = loop.time()
        await buffer.set_value(3)
        await asyncio.gather(first, second)
        self.assertEqual([value for value, _ in writes], [3])
        self.assertGreaterEqual(writes[0][1] - last_click, 0.1)

    async def test_return_to_original_pump_setting_has_no_hardware_write(self):
        boiler = SimulatedBoiler()
        boiler.page[27:29] = bytes((2, 6))
        boiler.page[-2:] = protocol.crc16(boiler.page[:-2])

        async def write(raw):
            await boiler.change({"P28": raw}, {"P28": 2}, catalog.INSTALLER)

        buffer = parameters.NumberWriteBuffer(write, asyncio.create_task, delay=0.01)
        await asyncio.gather(buffer.set_value(3), buffer.set_value(2))
        self.assertFalse(boiler.written_bases)
        self.assertFalse(boiler.history)

    async def test_new_clicks_during_readback_wait_for_the_first_write(self):
        started = asyncio.Event()
        release = asyncio.Event()
        writes = []

        async def write(value):
            writes.append(value)
            if len(writes) == 1:
                started.set()
                await release.wait()

        buffer = parameters.NumberWriteBuffer(write, asyncio.create_task, delay=0.01)
        first = asyncio.create_task(buffer.set_value(3))
        await started.wait()
        second = asyncio.create_task(buffer.set_value(4))
        last = asyncio.create_task(buffer.set_value(5))
        await asyncio.sleep(0.02)
        self.assertEqual(writes, [3])
        release.set()
        await asyncio.gather(first, second, last)
        self.assertEqual(writes, [3, 5])

    async def test_all_callers_see_failure_and_next_batch_can_retry(self):
        async def write(value):
            if value == 4:
                raise parameters.WriteError("readback failed")

        buffer = parameters.NumberWriteBuffer(write, asyncio.create_task, delay=0.01)
        outcomes = await asyncio.gather(
            buffer.set_value(3), buffer.set_value(4), return_exceptions=True
        )
        self.assertTrue(all(isinstance(error, parameters.WriteError) for error in outcomes))
        await buffer.set_value(5)

    async def test_removal_cancels_only_queued_input(self):
        started = asyncio.Event()
        release = asyncio.Event()
        writes = []

        async def write(value):
            writes.append(value)
            started.set()
            await release.wait()

        buffer = parameters.NumberWriteBuffer(write, asyncio.create_task, delay=0.01)
        active = asyncio.create_task(buffer.set_value(3))
        await started.wait()
        queued = asyncio.create_task(buffer.set_value(4))
        await asyncio.sleep(0)
        buffer.cancel_pending()
        with self.assertRaises(asyncio.CancelledError):
            await queued
        release.set()
        await active
        self.assertEqual(writes, [3])
