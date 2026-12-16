"""Acceptance checks with synthetic versions and service responses."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import alpha_suites
import audit_distribution
import lock_guard
import reconcile
import release_pair
import security_checks


class Gates(unittest.TestCase):
    def test_reviewed_locks_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)/'locks'
            shutil.copytree(lock_guard.ROOT/'locks', root)
            self.assertEqual(len(lock_guard.inventory(root)[0]), 56)
            f = root/'ontology.lock'
            raw = f.read_text()
            for content in (raw[:-2]+'z\n',raw+'other==1.0\n',raw+'--extra-index-url https://example.invalid\n'):
                f.write_text(content)
                with self.assertRaises(ValueError):
                    lock_guard.inventory(root)

    def test_runtime(self):
        for text in (b'from importlib import import_module as load\nload(name)',
                     b'import experiment_harness', b'__import__(name)'):
            with self.assertRaises(ValueError):
                audit_distribution.check_imports('mc_atlas/tool.py', text)
        for name in ('x/sitecustomize.py','x/usercustomize.py','x/load.pth','x/y.so'):
            with self.assertRaises(ValueError):
                audit_distribution.check_file(name, b'', 0)
        for name, data in [('view.js',b'eval(input)'), ('parse.py',b'pickle.loads(input)'),
                           ('.github/workflows/test.yml',b'uses: example/demo@main')]:
            with self.assertRaises(ValueError):
                security_checks.static(name, data)

    def test_conformance_requires_every_expected_outcome(self):
        vectors = [dict(name=name, active_passed=True, active_checks=[dict(passed=True) for _ in range(n)],
                        pending_checks=[dict(passed=True) for _ in range(m)])
                   for name,(n,m) in alpha_suites.COVERAGE.items()]
        for vector in vectors:
            if vector['name'] in alpha_suites.ADVISORIES:
                focus,shape,count=alpha_suites.ADVISORIES[vector['name']]
                results=[dict(focus=[f'<https://maneuvercalculus.org/conformance#{focus}>'],
                              shape=[f'<https://maneuvercalculus.org/ontology/validation/shape.{shape}>'],
                              severity=[alpha_suites.INFO])]
                results.extend(dict(severity=[alpha_suites.VIOLATION]) for _ in range(count))
                vector.update(observed=dict(validation=dict(conforms=count==0,results=results)))
        fixtures = [dict(name=name,passed=True,expected_conforms=ok,conforms=ok)
                    for name,ok in alpha_suites.FIXTURES.items()]
        report = dict(passed=True,alpha2=dict(fixtures=fixtures),baseline=dict(vectors=vectors))
        alpha_suites.compare(report, 0)
        with self.assertRaises(ValueError):
            alpha_suites.compare(report, 1)
        for vector in vectors:
            if vector['name'] in alpha_suites.ADVISORIES:
                validation=vector['observed']['validation']
                with patch.dict(validation,results=validation['results'][1:]), self.assertRaises(ValueError):
                    alpha_suites.compare(report, 0)
                with patch.dict(validation['results'][0],focus=[]), self.assertRaises(ValueError):
                    alpha_suites.compare(report, 0)
        for f in fixtures:
            for change in [dict(conforms=not f['conforms']), dict(passed=False), dict(error={}),
                           dict(expected_conforms=not f['conforms'], conforms=not f['conforms'])]:
                with patch.dict(f, change), self.assertRaises(ValueError):
                    alpha_suites.compare(report, 0)
        for row,field,value in [(vectors[-1],'name','changed'), (vectors[2],'active_passed',False),
                                (vectors[2],'active_checks',[]), (vectors[2],'pending_checks',[]),
                                (vectors[2]['pending_checks'][1],'passed',False),
                                (report,'passed',False)]:
            with patch.dict(row,{field:value}), self.assertRaises(ValueError):
                alpha_suites.compare(report, 0)

    def test_recovery_is_exact(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            version = '2.4.0a17'
            names = release_pair.names(version)
            data = {n:n.encode() for n in names}
            hashes = {n:hashlib.sha256(b).hexdigest() for n,b in data.items()}
            for n,b in data.items():
                (root/n).write_bytes(b)
            rows = [dict(filename=n, size=len(data[n]),digests={'sha256':hashes[n]}, yanked=False,
                         url='https://files.pythonhosted.org/'+n) for n in names]
            def fetch(url, maximum):
                if url.endswith('/json'):
                    return json.dumps(dict(info=dict(version=version, name='maneuver-calculus'), urls=rows)).encode()
                return data[url.split('/')[-1]]
            with patch.object(reconcile,'fetch',fetch), patch.object(reconcile,'provenance') as provenance:
                check = lambda: reconcile.listing(version,root,hashes,'a'*40)
                self.assertEqual(check(),set())
                self.assertEqual(provenance.call_count,2)
                rows.pop()
                self.assertEqual(check(),{names[1]})
                data[names[0]] = b'x'*len(data[names[0]])
                with self.assertRaises(ValueError):
                    check()
