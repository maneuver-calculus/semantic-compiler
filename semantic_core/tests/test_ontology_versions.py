"""The current-only distribution rejects earlier ontology execution identities."""
import builtins
import unittest
from unittest.mock import patch

from mc_mvp import Compiler, History
from mc_mvp.fixtures import context, record


class OntologyVersionTests(unittest.TestCase):
    def test_continuation_does_not_reuse_previous_compiler_identity(self):
        from mc_ontology import ONTOLOGY_CORE_VERSION
        self.assertEqual(ONTOLOGY_CORE_VERSION, 'mc-ontology-core/0.3.1-public.2')

    def _without_ontology_dependencies(self):
        original_import = builtins.__import__

        def guarded_import(name, *args, **kwargs):
            if name.split('.')[0] in ('mc_ontology', 'rdflib', 'owlrl', 'pyshacl'):
                raise AssertionError('Unexpected ontology dependency import: ' + name)
            return original_import(name, *args, **kwargs)

        return patch('builtins.__import__', side_effect=guarded_import)

    def _assert_historical_version_rejected(self, version):
        from mc_ontology import locked_profile

        profile = locked_profile()
        history = History()
        old_context = context([])
        old_context['ontology'] = profile
        old_context['versions'].update(core=version, ontology=profile['id'])
        history.append('context', old_context, record_time=0)
        source = record('historical-input', 'version-regression', [])
        source['ontology'] = {
            'data': '<urn:v:item> <urn:v:property> <urn:v:value> .',
            'format': 'nt', 'context': 'urn:v:frame',
        }
        history.append('record', source, record_time=1)
        with self._without_ontology_dependencies():
            with self.assertRaisesRegex(ValueError, 'unsupported historical engine version'):
                Compiler().compile(history, evaluation_time=1)

    def test_versioned_v010_input_is_explicitly_rejected(self):
        self._assert_historical_version_rejected('mc-ontology-core/0.1.0-public.2')

    def test_versioned_v020_input_is_explicitly_rejected(self):
        self._assert_historical_version_rejected('mc-ontology-core/0.2.0-public.2')

    def test_versioned_v030_input_is_explicitly_rejected(self):
        self._assert_historical_version_rejected('mc-ontology-core/0.3.0-public.2')

    def test_native_compile_and_replay_need_no_ontology_dependencies(self):
        history = History()
        history.append('context', context([]), record_time=0)
        history.append('record', record('native-input', 'version-regression', []), record_time=1)
        with self._without_ontology_dependencies():
            world = Compiler().compile(history, evaluation_time=1)
            snapshot = history.save_snapshot(world)
            self.assertEqual(history.replay(snapshot)['semantic_digest'], world['semantic_digest'])


if __name__ == '__main__':
    unittest.main()
