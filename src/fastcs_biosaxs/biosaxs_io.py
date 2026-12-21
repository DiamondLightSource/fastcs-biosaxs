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

    async def update(self, attr: AttrR[float, BiosaxsAttributeIORef]) -> None:
        reply = await self._controller.read(attr.io_ref.name)
        await attr.update(attr.dtype(reply))

    async def send(
        self, attr: AttrW[float, BiosaxsAttributeIORef], value: float
    ) -> None:
        await self._controller.write(attr.io_ref.name, value)
