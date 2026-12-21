import asyncio
import re
from dataclasses import dataclass

from fastcs.attributes import AttrR
from fastcs.controllers import Controller
from fastcs.methods import scan

STX, ETX = b"\x02", b"\x03"  # Exporter framing, confirmed on the robot
ALLOWED = re.compile(r"READ [A-Za-z0-9_]+")  # only send read commands for now


@dataclass
class BiosaxsSettings:
    host: str = "localhost"
    port: int = 9001


class BiosaxsController(Controller):
    temperature_seu = AttrR(float, description="TemperatureSEU (degC)")

    def __init__(self, settings: BiosaxsSettings):
        super().__init__()
        self._settings = settings
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None

    async def connect(self) -> None:
        self._reader, self._writer = await asyncio.wait_for(
            asyncio.open_connection(self._settings.host, self._settings.port), 5
        )
        self._connected = True

    async def _read(self, name: str) -> str:
        request = f"READ {name}"
        if not ALLOWED.fullmatch(request):
            raise ValueError(f"Refusting to send: {request}")
        assert self._reader is not None and self._writer is not None
        self._writer.write(STX + request.encode() + ETX)
        await self._writer.drain()  # waits until outbox has gone
        while True:
            frame = await asyncio.wait_for(self._reader.readuntil(ETX), 5)
            # take off end and start bytes then turn back into text
            reply = frame[:-1].lstrip(STX).decode()
            if not reply.startswith("EVT:"):
                break
        if not reply.startswith("RET:"):
            raise RuntimeError(f"{request}: {reply}")
        return reply[4:]

    @scan(2.0)
    async def update_temperature_seu(self) -> None:
        await self.temperature_seu.update(float(await self._read("TemperatureSEU")))
