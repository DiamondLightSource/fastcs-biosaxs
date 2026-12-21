"""Interface for ``python -m fastcs_biosaxs``."""

from fastcs.launch import launch

from . import __version__
from .controller import BiosaxsController

__all__ = ["main"]


def main() -> None:
    """Launch the FastCS BioSAXS IOC from a yaml config."""
    launch(BiosaxsController, version=__version__)


if __name__ == "__main__":
    main()
