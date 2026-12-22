import asyncio
import re
from dataclasses import dataclass

from fastcs.attributes import AttrR, AttrRW
from fastcs.controllers import Controller
from fastcs.methods import command, scan

from fastcs_biosaxs.biosaxs_io import BiosaxsAttributeIO, BiosaxsAttributeIORef

STX, ETX = b"\x02", b"\x03"  # Exporter framing, confirmed on the robot
READ_CMD = re.compile(r"READ [A-Za-z0-9_]+")
WRITE_CMD = re.compile(r"WRTE TemperatureSEUSetpoint -?\d+\.\d{2}")
WRITEABLE = {"TemperatureSEUSetpoint"}


@dataclass
class BiosaxsSettings:
    host: str = "localhost"
    port: int = 9001


class BiosaxsController(Controller):
    temperature_seu = AttrR(
        float,
        io_ref=BiosaxsAttributeIORef("TemperatureSEU"),
        description="TemperatureSEU (degC)",
    )
    temperature_seu_setpoint = AttrRW(
        float,
        io_ref=BiosaxsAttributeIORef("TemperatureSEUSetpoint"),
        description="TemperatureSEUSetpoint (degC)",
    )
    temperature_sample_storage = AttrR(
        float,
        io_ref=BiosaxsAttributeIORef("TemperatureSampleStorage"),
        description="TemperatureSampleStorage (degC)",
    )
    temperature_sample_storage_setpoint = AttrRW(
        float,
        io_ref=BiosaxsAttributeIORef("TemperatureSampleStorageSetpoint"),
        description="TemperatureSampleStorageSetpoint (degC)",
    )
    detergent_level = AttrR(
        float,
        io_ref=BiosaxsAttributeIORef("DetergentLevel"),
        description="DetergentLevel (%)",
    )
    detergent_empty = AttrR(
        bool,
        io_ref=BiosaxsAttributeIORef("DetergentEmpty"),
        description="DetergentEmpty",
    )
    water_level = AttrR(
        float, io_ref=BiosaxsAttributeIORef("WaterLevel"), description="WaterLevel (%)"
    )
    waste_level = AttrR(
        float, io_ref=BiosaxsAttributeIORef("WasteLevel"), description="WasteLevel (%)"
    )
    water_empty = AttrR(
        bool, io_ref=BiosaxsAttributeIORef("WaterEmpty"), description="WaterEmpty"
    )
    waste_full = AttrR(
        bool, io_ref=BiosaxsAttributeIORef("WasteFull"), description="WasteFull"
    )
    cover_open = AttrR(
        bool, io_ref=BiosaxsAttributeIORef("CoverOpen"), description="CoverOpen"
    )
    flooding = AttrR(
        bool, io_ref=BiosaxsAttributeIORef("Flooding"), description="Flooding"
    )
    collision_detected = AttrR(
        bool,
        io_ref=BiosaxsAttributeIORef("CollisionDetected"),
        description="CollisionDetected",
    )
    hardware_init_pending = AttrR(
        bool,
        io_ref=BiosaxsAttributeIORef("HardwareInitPending"),
        description="HardwareInitPending",
    )
    clean_venturi_ok = AttrR(
        bool,
        io_ref=BiosaxsAttributeIORef("CleanVenturiOK"),
        description="CleanVenturiOK",
    )
    overflow_venturi_ok = AttrR(
        bool,
        io_ref=BiosaxsAttributeIORef("OverflowVenturiOK"),
        description="OverflowVenturiOK",
    )
    vacuum_ok = AttrR(
        bool, io_ref=BiosaxsAttributeIORef("VacuumOK"), description="VacuumOK"
    )
    power12_ok = AttrR(
        bool, io_ref=BiosaxsAttributeIORef("Power12OK"), description="Power12OK"
    )
    plc_state = AttrR(
        str, io_ref=BiosaxsAttributeIORef("PLCState"), description="PLCState"
    )
    state = AttrR(str, description="State")
    status = AttrR(str, description="Status")

    def __init__(self, settings: BiosaxsSettings):
        super().__init__(ios=[BiosaxsAttributeIO(self)])
        self._settings = settings
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        # scans with the same period run concurrently, so serialise socket access
        self._lock = asyncio.Lock()

    async def connect(self) -> None:
        self._reader, self._writer = await asyncio.wait_for(
            asyncio.open_connection(self._settings.host, self._settings.port), 5
        )
        self._connected = True

    async def _request(self, request: str) -> str:
        """Send one framed command and return decoded reply
        e.g. "READ State" -> "RET:Ready", "WRTE TemperatureSEUSetpoint 7.00" -> "NULL"
        """
        if not (READ_CMD.fullmatch(request) or WRITE_CMD.fullmatch(request)):
            raise ValueError(f"Refusing to send: {request}")
        assert self._reader is not None and self._writer is not None
        async with self._lock:  # one request/reply on the socket at a time
            self._writer.write(STX + request.encode() + ETX)
            await self._writer.drain()  # waits until outbox has gone
            while True:
                frame = await asyncio.wait_for(self._reader.readuntil(ETX), 5)
                # take off end and start bytes then turn back into text
                reply = frame[:-1].lstrip(STX).decode()
                if not reply.startswith("EVT:"):
                    return reply

    async def read(self, name: str) -> str:
        request = f"READ {name}"
        reply = await self._request(request)
        if not reply.startswith("RET:"):
            raise RuntimeError(f"{request}: {reply}")
        return reply[4:]

    async def write(self, name: str, value: float):
        if name not in WRITEABLE:
            raise ValueError(f"{name} is not writeable")
        state = await self.read("State")
        if state != "Ready":
            raise RuntimeError(f"Not writing unless state is ready, state is {state!r}")
        request = f"WRTE {name} {value:.2f}"
        reply = await self._request(request)
        if not (reply == "NULL" or reply.startswith("RET:")):
            raise RuntimeError(f"{request}: {reply}")

    @scan(1.0)
    async def update_state(self) -> None:
        await self.state.update(await self.read("State"))

    @scan(1.0)
    async def update_status(self) -> None:
        await self.status.update(await self.read("Status"))

    @command()
    async def clean(
        self,
    ) -> None:
        raise NotImplementedError("Clean not enabled yet")
