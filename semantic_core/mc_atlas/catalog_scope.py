"""The fixture has its own closed namespace, digest and date, never an Enterprise alias."""
from contextlib import contextmanager
from contextvars import ContextVar
from mc_corpus import catalog


class _Fixture:
    BUNDLE_SHA256 = '3060b8222560e78eb0e55db713ca58948b79915b7ccff91125ec2823ad5e8a85'
    BUNDLE_URL = 'urn:sha256:' + BUNDLE_SHA256
    COLLECTION = 'x-mitre-collection--fixture'
    COMMIT = 'synthetic'
    RELEASE = 'fixture/1'
    DATE = '2026-12-15'


_fixture = ContextVar('synthetic_calendar_fixture', default=False)


@contextmanager
def synthetic_calendar():
    token = _fixture.set(True)
    try:
        yield
    finally:
        _fixture.reset(token)


def identity():
    return _Fixture if _fixture.get() else catalog
