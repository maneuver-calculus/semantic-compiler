"""DRY_RUN_STUB integration with the accepted WS1 semantic core."""
from .release import load_release, PublicRelease
from .adapter import compile_world, evaluate_mission, ingest_observation, explain_result, make_capture, Session
from .frontier import (load_orion_frontier, begin_orion_frontier, advance_orion,
                       save_frontier_session, load_frontier_session, explain_frontier_result, FrontierSession)

ADAPTER_VERSION = '1.1.0'

__all__ = ['load_release', 'PublicRelease', 'compile_world', 'evaluate_mission', 'ingest_observation',
           'explain_result', 'make_capture', 'Session', 'load_orion_frontier', 'begin_orion_frontier',
           'advance_orion', 'save_frontier_session', 'load_frontier_session', 'explain_frontier_result',
           'FrontierSession', 'ADAPTER_VERSION']
