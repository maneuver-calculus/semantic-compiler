"""Explicit access to the current compilation runtime."""
from . import compile_records, _exports

__getattr__ = _exports(__name__)
