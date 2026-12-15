"""Compatibility access to the source-locked ontology implementation."""
from . import _exports

__getattr__ = _exports(__name__)
