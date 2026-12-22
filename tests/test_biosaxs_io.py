import pytest
from fastcs.attributes import AttrRW
from pytest_mock import MockerFixture

from fastcs_biosaxs.biosaxs_io import BiosaxsAttributeIO, BiosaxsAttributeIORef


@pytest.mark.parametrize(
    "dtype, reply, expected",
    [
        (float, "6.0", 6.0),
        (bool, "true", True),
        (bool, "false", False),
        (str, "Ready", "Ready"),
    ],
)
@pytest.mark.asyncio
async def test_io_update_converts_reply_to_dtype(
    dtype, reply, expected, mocker: MockerFixture
):
    controller = mocker.AsyncMock()
    controller.read.return_value = reply
    io = BiosaxsAttributeIO(controller)
    attr = AttrRW(dtype, io_ref=BiosaxsAttributeIORef("ReadValue"))
    await io.update(attr)
    controller.read.assert_awaited_once_with("ReadValue")
    assert attr.get() == expected
