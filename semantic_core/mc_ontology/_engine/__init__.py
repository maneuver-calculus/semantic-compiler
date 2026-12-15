"""Explicitly selected ontology execution in the native compiler.

Imports are lazy so legacy MVP histories remain standard-library-only.
"""
ONTOLOGY_CORE_VERSION = 'mc-ontology-core/0.3.1-public.2'


def locked_profile():
    from .package import locked_profile as implementation
    return implementation()


def compile_records(events, *, evaluation_time, profile):
    from .runtime import compile_records as implementation
    return implementation(events, evaluation_time=evaluation_time, profile=profile)
