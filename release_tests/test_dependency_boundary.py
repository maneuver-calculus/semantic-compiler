"""Profile failures must precede any write. Exercise imports without site packages."""
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[1]


class BoundaryTests(unittest.TestCase):
    def isolated(self, program):
        with tempfile.TemporaryDirectory() as directory:
            base = f"import sys\nsys.path.insert(0, {str(ROOT/'semantic_core')!r})\n"
            subprocess.run([sys.executable, "-I", "-B", "-S", "-c", base + textwrap.dedent(program)],
                           cwd=directory, check=True)

    def test_public_imports_are_lazy(self):
        self.isolated("""
            import importlib, pkgutil, mc_ontology, mc_world.pipeline, mc_mvp
            from mc_ontology.package import locked_profile
            from mc_ontology.runtime import compile_records
            for item in pkgutil.iter_modules(mc_ontology.__path__):
                if not item.name.startswith('_'):
                    importlib.import_module('mc_ontology.' + item.name)
            assert not set(mc_ontology.TESTED).intersection(sys.modules)
            try:
                compile_records([], evaluation_time=0, profile=locked_profile())
            except mc_ontology.OntologyDependencyError as e:
                assert set(e.missing) == set(mc_ontology.TESTED)
                assert 'DEPENDENCIES.md' in str(e)
                assert isinstance(e.__cause__, ModuleNotFoundError)
            else:
                raise AssertionError('provider unavailable')
        """)

    def test_unrelated_failures_propagate(self):
        self.isolated("""
            import mc_ontology as api
            from unittest.mock import patch
            for failure in (ModuleNotFoundError('unrelated', name='internal_leaf'),
                            ImportError('broken implementation'), RuntimeError('invalid state')):
                with patch.object(api, 'import_module', side_effect=failure):
                    try:
                        api.require_ontology()
                    except Exception as error:
                        assert error is failure
                    else:
                        raise AssertionError('missing failure')
        """)

    def test_admission_carriers_and_compiler_are_atomic(self):
        self.isolated("""
            from mc_mvp import Compiler, History
            from mc_mvp.fixtures import context, record
            from mc_world.pipeline import WorldSession
            from mc_world.extraction import ScriptedExtractor
            from mc_ontology import locked_profile, ONTOLOGY_CORE_VERSION, OntologyDependencyError
            def refused(fn):
                try: fn()
                except OntologyDependencyError: return
                raise AssertionError('no refusal')
            world = WorldSession('test', ScriptedExtractor({}))
            world.advance([], evaluation_time=1, checkpoint='native')
            original = world.path.read_bytes()
            refused(lambda: world.admit_ontology('', source_id='case', context='urn:test', evaluation_time=2))
            assert world.path.read_bytes() == original
            h = History()
            c = context([])
            c['ontology'] = locked_profile()
            c['versions'].update(core=ONTOLOGY_CORE_VERSION, ontology=c['ontology']['id'])
            h.append('context', c, record_time=0)
            before = h.events
            refused(lambda: Compiler().compile(h, evaluation_time=0))
            r = record('case','example',[])
            r['ontology'] = dict(data='', context='urn:test', format='nt',
                                 inputs={'schema_version':'mc-ontology-inputs/1','items':[]})
            refused(lambda: h.append('record', r, record_time=1))
            assert h.events == before
        """)

    def test_authoring_does_not_create_output(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp) / "case"
            r = subprocess.run([sys.executable, "-I", "-B", "-S", str(ROOT / "author_case.py"),
                                "--source", "absent", "--context", "urn:test", "--at", "1",
                                "--out", str(dest)], cwd=temp, capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("OntologyDependencyError", r.stderr)
            self.assertFalse(dest.exists())

    def test_adapter_uses_only_explicit_callback(self):
        self.isolated("""
            from types import SimpleNamespace
            from unittest.mock import patch
            from mc_adapter.runner import capture_run
            data = dict(checkpoint_id='C0', mission_id='test', control=dict(output_task='test'))
            args = dict(condition='A', release_directory='.', output_directory='out',
                        run_id='local', evaluation_time=1)
            with patch('mc_adapter.runner.load_release',
                       return_value=SimpleNamespace(data=data,input_digest='test',manifest={})):
                try: capture_run(**args)
                except ValueError as error: assert 'baseline_capture' in str(error)
                else: raise AssertionError()
                class CallbackInvoked(Exception): pass
                def callback(*args): raise CallbackInvoked()
                try: capture_run(**args, baseline_capture=callback)
                except CallbackInvoked: pass
                else: raise AssertionError()
        """)
