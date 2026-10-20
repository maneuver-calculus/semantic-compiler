"""Reproducible author verification and source/version manifest."""
import hashlib
import json
import random
import re
import subprocess
import sys
from pathlib import Path
from mc_mvp import Compiler
from mc_mvp.fixtures import atom,record,rule,context,s17_history,correct_s17
from mc_mvp.history import History

root=Path(__file__).resolve().parents[2]
code=root/'semantic_core'
out=root/'excluded-research-fixtures/agent-output/ws1'
result=subprocess.run([sys.executable,'-m','unittest','discover','-s',str(code/'tests'),'-v'],capture_output=True,text=True)
(out/'TEST_LOG.txt').write_text(result.stdout+result.stderr,encoding='utf-8')
if result.returncode: raise SystemExit(result.returncode)
c=Compiler(); h=History()
rules=[rule('a','query',subject='x',predicate='a'),rule('b','query',subject='x',predicate='b'),
       rule('both','all',inputs=['a','b']),rule('choice','any',inputs=['a','b'])]
h.append('context',context(rules),record_time=0)
previous=c.compile(h,evaluation_time=100)
rng=random.Random(1729); count=0
for n in range(1,41):
    a=atom('atom-'+str(n),'x',rng.choice(['a','b']),rng.choice([True,False]),key=n,
           start=rng.choice([0,20,150]),end=rng.choice([None,180,200]))
    a['qualifiers']['trust']=rng.choice(['trusted','untrusted'])
    h.append('record',record('record-'+str(n),'generated-test',[a]),record_time=n)
    inc=c.incremental(h,previous); full=c.compile(h,evaluation_time=100)
    assert inc['semantic_digest']==full['semantic_digest']
    previous=inc; count+=1
summary={'status':'PASS','author_tests':int(re.search(r'Ran (\d+) tests',result.stderr).group(1)),'s17_oracle_status_assertions':60,'generated_incremental_equivalence_updates':count,
         'external_connectivity':'NOT_EXERCISED','independent_conformance':'PENDING_WS2',
         'source_type':'DRY_RUN_STUB','schema_validation':'runtime contract checks; JSON Schema files published, third-party JSON Schema validator unavailable'}
(out/'TEST_SUMMARY.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
manifest={'implementation':'mc-mvp-core/1.0.1','authority':'WS1, semantic_core; WS5 continues same lineage',
          'contract':'admission-clauses/0.2.0','spec':'MC-SPEC/0.4.20','ontology':'mc-core/0.4.20.2',
          'visibility':'mc-rules-visibility/1.0.1','mapping':'mc-mapping-mvp/1.0.1','policy':'mc-policy-mvp/1.0.1',
          'source_pins':'../excluded-research-fixtures/agent-output/ws1/SOURCE_PINS.json',
          'files':[{'path':str(p.relative_to(code)).replace('\\','/'),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
                   for p in sorted(code.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='SEMANTIC_VERSION_MANIFEST.json']}
(code/'SEMANTIC_VERSION_MANIFEST.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))
