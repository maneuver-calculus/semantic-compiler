"""R4 local example revision. Run with the installed ontology profile in a fresh venv."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import runpy
import subprocess
import sys

from mc_ontology import locked_profile, SOURCES

HERE = Path(__file__).resolve().parent
HISTORY = HERE/'fixture_history'
ALPHA = SOURCES/'alpha2'
FIXTURES = ALPHA/'tests/fixtures'
PROFILE = 'd967b1ae37e738937cfb9abfcaf0ef8e00af76e8961b9d89dcf626e4a1c4b612'


def require(ok, label):
    if not ok:
        raise ValueError(label)


def check_history():
    from rdflib import Dataset, Graph, URIRef
    from rdflib.namespace import SH
    from pyshacl import validate
    from mc_ontology.package import package
    from mc_ontology.runtime import evaluate_graph
    from mc_ontology.conformance import VECTOR_BASE, compare_expectations
    old = Dataset().parse(HISTORY/'baseline/conformance/vectors.trig', format='trig')
    new = Dataset().parse(SOURCES/'baseline/conformance/vectors.trig', format='trig')
    pkg = package()
    expected = json.loads((SOURCES/'baseline/conformance/expected.json').read_bytes())
    for name in (key for key in expected if not key.startswith('_')):
        uri = URIRef(VECTOR_BASE + name)
        a,b = (pkg.migrate(data.graph(uri)) for data in (old,new))
        if name != 'V-C3-1':
            require(set(a)==set(b), 'unexpected vector change '+name)
            continue
        subject = URIRef('urn:mc:source-review:2026-10-13:V-C3-1:candidate-1:channel_subject')
        require(len(b-a)==3 and not len(a-b), name+' addition count')
        for state in ('cs0_ch','cs1_ch'):
            require((URIRef(VECTOR_BASE+state),URIRef('https://maneuvercalculus.org/ontology/state/condition.entity'),
                     subject) in b, 'channel binding')
        for data,good in ((a,False),(b,True)):
            result = evaluate_graph(data, source_ids=['preserved-vector:'+name],context=str(uri),validate_input=False)
            checks = compare_expectations(expected[name],result,pkg.migrate_node)
            require(checks['active_passed'] is good and checks['pending_passed'] is True, name)
            require(len(result['validation']['results'])==(0 if good else 2),name+' violations')
            if not good:
                require(all(any('shape.coordinate_fact' in v for v in row['shape'])
                            for row in result['validation']['results']), 'expected coordinate violations')
    print('PASS V-C3-1 original rejected, corrected validated, both availability checks preserved, 19 other inputs unchanged')
    for name,n in [('generalized-positive.ttl',9),('legacy-unary.ttl',10),('legacy-promoted.ttl',10)]:
        a = Graph().parse(HISTORY/'alpha2/tests/fixtures'/name)
        b = Graph().parse(FIXTURES/name)
        require(not len(a-b) and len(b-a)==n, name+' additive delta')
        g = Graph().parse(ALPHA/'generated/rdf/mc-core-0.5.0-alpha.2.ttl') + a
        shapes = Graph().parse(ALPHA/'generated/shacl/shapes-0.5.0-alpha.2.ttl')
        valid,report,_ = validate(g,shacl_graph=shapes,inference='owlrl',advanced=True,inplace=False)
        missing = sorted(str(path).split('/')[-1] for path in report.objects(None,SH.resultPath))
        paths = (['occurrence.instantiates','occurrence.uses_variant','named.name','named.rule','named.collapses_states']
                 if n==9 else ['condition.order_key','kind','variable.order_kind','variable.origin'])
        require(not valid and missing==sorted(paths), name+' wrong negative control '+str(missing))
        print('PASS',name,n,'additions, historical omissions confirmed',missing)
    promote=runpy.run_path(str(ALPHA/'tools/promote_unary_state.py'))['promote_graph']
    for root in [HISTORY/'alpha2/tests/fixtures',FIXTURES]:
        g=Graph().parse(root/'legacy-unary.ttl')
        info=promote(g)
        require(info==json.loads((FIXTURES/'legacy-promotion-report.json').read_bytes()),'promotion counts')
        require(set(g)==set(Graph().parse(root/'legacy-promoted.ttl')),'promotion graph mismatch')
    print('PASS original and corrected unary promotion reproduce both graphs')


def replay(folder):
    from mc_mvp import History
    items=json.loads((folder/'index.json').read_bytes())
    require(len(items)==7, 'snapshot count')
    for case,label in items:
        snap=json.loads((folder/label).read_bytes())
        fresh=History(folder/case).replay(snap['snapshot_id'])
        require(fresh['ontology']==snap['world']['ontology'] and
                fresh['semantic_digest']==snap['world']['semantic_digest'],label+' replay')
    print('PASS seven full ontology and semantic digest comparisons in a fresh process')


def ordinary(folder):
    from mc_mvp import History
    from mc_world.pipeline import WorldSession
    from mc_world.extraction import ScriptedExtractor
    from mc_ontology.package import package,rows
    from rdflib import Graph
    directory=folder/'rejected'
    session=WorldSession(directory,ScriptedExtractor({}))
    context='urn:mc:test:ctx'
    seed=session.admit_ontology('<urn:revision:seed> <urn:revision:status> "first" .',
                                source_id='seed',context=context,evaluation_time=0)
    prior=History(session.path).events
    for file in [FIXTURES/'generalized-negative.ttl',*sorted((HISTORY/'alpha2/tests/fixtures').glob('*.ttl'))]:
        try:
            session.admit_ontology(file.read_text(),source_id=file.name,context=context,evaluation_time=0)
        except ValueError:
            require(session.current()==seed and History(session.path).events==prior,'non-atomic rejection')
        else:
            raise ValueError('expected rejection '+file.name)
    print('PASS four rejected alpha inputs leave previous history intact')
    index=[]
    for case in json.loads((HISTORY/'ordinary.json').read_bytes()):
        name,context=case['id'],case['context']
        session=WorldSession(folder/name,ScriptedExtractor({}))
        for i,step in enumerate(case['steps'],1):
            label=f'{name}-{i}'
            path=(HISTORY if step['source'].startswith('ordinary/') else FIXTURES)/step['source']
            data=path.read_text()
            args=dict(data=data,source_id=label,context=context,evaluation_time=step['evaluation_time'])
            if 'inputs' in step:
                args['inputs']=json.loads((HISTORY/step['inputs']).read_bytes())
            snap=session.admit_ontology(**args)
            frame,=snap['world']['ontology']['contexts']
            require(snap['world']['ontology']['profile']==locked_profile(), 'profile mismatch')
            query=session.query_ontology(context=context)
            incident=session.project_ontology({'lens':'incident','context':context})
            triples={tuple(t['triple']) for t in query['triples']}
            require(query['validation']['conforms'] and incident['evidence']==frame and
                    query['contexts'][0]=={k:v for k,v in frame.items() if k not in ('asserted','derived')}
                    and triples==set(map(tuple,frame['asserted']+frame['derived'])), label+' evidence')
            source=package().migrate(Graph().parse(data=data,format='turtle'))
            require(set(map(tuple,rows(source)))<=set(map(tuple,frame['asserted'])),label+' input retention')
            for eq in step.get('present',[]):
                require(tuple(eq) in triples,label+' missing expected triple')
            for eq in step.get('absent',[]):
                require(tuple(eq) not in triples,label+' unexpected triple')
            if step.get('forbid_generalized_satisfaction'):
                require(not any(t[1].endswith('/condition.satisfies>') for t in frame['derived']),
                        label+' unexpected generalized satisfaction')
            if step.get('expect_unordered'):
                require('write-order-policy-unresolved' in json.dumps(frame),label+' missing order qualification')
            (folder/(label+'.json')).write_text(json.dumps(snap))
            index.append((str(session.path.relative_to(folder)),label+'.json'))
            print('PASS admission, query and projection',label,sha256(data.encode()).hexdigest(), flush=True)
    (folder/'index.json').write_text(json.dumps(index))
    subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--replay',str(folder)],
                   env={k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME')} |
                       {'PYTHONHASHSEED':'5','PYTHONNOUSERSITE':'1'},check=True)


if __name__=='__main__':
    require(locked_profile()['digest']==PROFILE, 'wrong installation')
    if len(sys.argv)==3 and sys.argv[1]=='--replay':
        replay(Path(sys.argv[2]))
    else:
        check_history()
        with TemporaryDirectory() as temp:
            ordinary(Path(temp))
