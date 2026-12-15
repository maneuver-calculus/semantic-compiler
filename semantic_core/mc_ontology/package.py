"""Source inspection is independent of graph construction."""
from . import SOURCES, locked_profile, _exports

__getattr__ = _exports(__name__)


def package():
    return __getattr__("package")()
