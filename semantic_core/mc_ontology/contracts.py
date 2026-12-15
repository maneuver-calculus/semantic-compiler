"""Carrier names are data. Detailed input checks invoke the selected provider."""
from . import _exports
from ._engine.contracts import MODULES, VERSION

__getattr__ = _exports(__name__)


def validate_inputs(value):
    return __getattr__("validate_inputs")(value)
