from dataclasses import KW_ONLY, dataclass

from fastcs.attributes import AttributeIO, AttributeIORef, AttrR, AttrW
from fastcs.datatypes import DType_T


@dataclass
class BiosaxsAttributeIORef(AttributeIORef):
    name: str
    _: KW_ONLY
    update_period: float | None = 1.0


class BiosaxsAttributeIO(AttributeIO[DType_T, BiosaxsAttributeIORef]):
    def __init__(self, controller):
        super().__init__()
        self._controller = controller

    async def update(self, attr: AttrR[DType_T, BiosaxsAttributeIORef]) -> None:
        reply = await self._controller.read(attr.io_ref.name)
        if attr.dtype is bool:  # fastcs casts with bool(), so "false" would be True
            if reply not in ("true", "false"):
                raise ValueError(f"{attr.io_ref.name}: not a boolean: {reply!r}")
            await attr.update(reply == "true")
        else:
            await attr.update(reply)  # fastcs casts to attr.dtype

    async def send(
        self, attr: AttrW[DType_T, BiosaxsAttributeIORef], value: DType_T
    ) -> None:
        await self._controller.write(attr.io_ref.name, value)
