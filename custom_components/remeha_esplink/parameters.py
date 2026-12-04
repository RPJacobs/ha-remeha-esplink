"""Validated read and write of Calenta PCU-03 parameter pages."""

import asyncio

from .parameter_catalog import PAGE_SIZE, PARAMETERS, USER
from .protocol import ProtocolError, crc16

BLOCK_SIZE = 16
BLOCKS_PER_PAGE = PAGE_SIZE // BLOCK_SIZE
FIRST_BLOCK = 0x14
SECOND_BLOCK = FIRST_BLOCK + BLOCKS_PER_PAGE


class NumberWriteBuffer:
    """Apply the last value for one number after the controls have been idle."""

    def __init__(self, write, create_task, delay=2.0):
        self._write = write
        self._create_task = create_task
        self._delay = delay
        self._lock = asyncio.Lock()
        self._pending = None

    async def set_value(self, value):
        self._value = value
        self._deadline = asyncio.get_running_loop().time() + self._delay
        if self._pending is None:
            self._pending = self._create_task(self._flush())
        # All callers in this burst receive the result of the same transaction.
        await asyncio.shield(self._pending)

    async def _flush(self):
        async with self._lock:
            loop = asyncio.get_running_loop()
            while (remaining := self._deadline - loop.time()) > 0:
                await asyncio.sleep(remaining)
            value = self._value
            self._pending = None
            # New input now forms a second batch, after readback of this write.
            await self._write(value)

    def cancel_pending(self):
        """Discard queued input on removal, allowing an active write to finish."""
        if self._pending is not None:
            self._pending.cancel()
            self._pending = None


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
        if parameter is None or not parameter.write or parameter.level > level:
            raise ValueError(f"{key} is niet wijzigbaar op dit parameterniveau")
        minimum, maximum = parameter.limits or (0, len(parameter.choices) - 1)
        if type(value) is not int or not minimum <= value <= maximum:
            raise ValueError(f"{key} requires a whole number from {minimum} to {maximum}")
    page, *other_pages = {PARAMETERS[key].page for key in changes}
    if other_pages:
        raise ValueError("Wijzigingen mogen maar één parameterpagina tegelijk raken")
    return page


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

    async def write_page(self, page, base=FIRST_BLOCK):
        """Write the four blocks belonging to the selected parameter page."""
        for index in range(BLOCKS_PER_PAGE):
            start = index * BLOCK_SIZE
            await self.command(0x11, base + index, page[start : start + BLOCK_SIZE])
            await asyncio.sleep(0.12)

    async def verify(self, expected, reads, base=FIRST_BLOCK):
        """Compare complete validated pages instead of individual bytes."""
        for _ in range(reads):
            await asyncio.sleep(0.2)
            if await self.read_page(base) != expected:
                raise ProtocolError("Parameter readback differs from expected page")

    async def change(self, changes, expected, level=USER):
        """Verify the baseline, apply the change and recover on failure."""
        page = validate_changes(changes, level)
        base = SECOND_BLOCK if page else FIRST_BLOCK
        first = await self.read_page()
        if not (20 <= first[0] <= 90 and 40 <= first[1] <= 65):
            raise WriteError("The current page does not match the supported Calenta profile")
        original = await self.read_page(base) if page else first
        await self.verify(original, 1, base)
        target = bytearray(original)
        for key, value in changes.items():
            parameter = PARAMETERS[key]
            if expected.get(key) != parameter.raw(original):
                raise WriteError(f"{key} changed since it was displayed; refresh first")
            target[parameter.offset % PAGE_SIZE] = value & 0xFF
        if changes.keys() & {"P28", "P29"}:
            minimum = PARAMETERS["P28"].raw(target)
            maximum = PARAMETERS["P29"].raw(target)
            if not 2 <= minimum <= maximum <= 10:
                raise WriteError("De minimale pompsnelheid moet lager dan of gelijk aan de maximale zijn")
        if changes.keys() & {"P75", "P76"}:
            minimum = PARAMETERS["P75"].raw(target)
            maximum = PARAMETERS["P76"].raw(target)
            if not (1 <= minimum <= maximum <= 15 and maximum >= 3):
                raise WriteError("De minimale wachttijd mag niet groter zijn dan de maximale")
        target[-2:] = crc16(target[:-2])
        if target == original:
            return original
        attempted = False
        try:
            await self.command(0x08, 0x0C)
            await asyncio.sleep(0.2)
            attempted = True
            await self.write_page(target, base)
            await self.verify(target, 2, base)
            await self.command(0x1F, 0x0C)
            await self.verify(target, 1, base)
        except Exception as error:
            try:
                if attempted:
                    await self.command(0x08, 0x0C)
                    await self.write_page(original, base)
                    await self.verify(original, 2, base)
            except Exception as restore_error:
                raise WriteError("Could not verify recovery; further writes disabled", uncertain=True) from restore_error
            finally:
                try:
                    await self.command(0x1F, 0x0C)
                except Exception as exit_error:
                    raise WriteError("Could not verify service exit; further writes disabled", uncertain=True) from exit_error
            if attempted:
                try:
                    await self.verify(original, 1, base)
                except Exception as verify_error:
                    raise WriteError("Could not verify restored page; further writes disabled", uncertain=True) from verify_error
            raise WriteError("Write not applied; configuration unchanged or restored") from error
        return bytes(target)
