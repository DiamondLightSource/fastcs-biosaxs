import subprocess
import sys

from fastcs import __version__ as fastcs_version

from fastcs_biosaxs import __version__


def test_cli_version():
    cmd = [sys.executable, "-m", "fastcs_biosaxs", "--version"]
    output = subprocess.check_output(cmd).decode().strip().splitlines()
    assert output == [
        f"BiosaxsController: {__version__}",
        f"FastCS: {fastcs_version}",
    ]
