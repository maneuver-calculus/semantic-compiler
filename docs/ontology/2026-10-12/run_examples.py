"""Compile serialized examples and replay each snapshot in a fresh process."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def save(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True)+'\n')


def replay(directory):
    from mc_mvp import History, Compiler
    receipt=[]
    for expected in sorted(directory.glob('snapshot-*.json')):
        snapshot=json.loads(expected.read_text())
        history=History(directory/'world/history.sqlite3')
        try:
            actual=history.replay(snapshot['snapshot_id'])
        except AssertionError:
            stored=history.snapshot(snapshot['snapshot_id'])
            observed=Compiler().compile(history,evaluation_time=stored['evaluation_time'],prefix=stored['history_prefix'])
            save(directory/('replay-mismatch-'+expected.name),observed)
            raise
        assert snapshot['world']['ontology']==actual['ontology'], str(expected)
        receipt.append({'snapshot_id':snapshot['snapshot_id'],'ontology_equal':True,
                        'snapshot_sha256':hashlib.sha256(expected.read_bytes()).hexdigest()})
    save(directory/'fresh-process-replay.json',receipt)
    print('fresh-process replay:',directory.name,len(receipt),'snapshots',flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--replay',type=Path)
    args=parser.parse_args()
    if args.replay:
        replay(args.replay);return
    if args.output is None:parser.error('--output is required')
    args.output.mkdir(parents=True,exist_ok=False)
    from mc_world.pipeline import WorldSession
    from mc_world.extraction import ScriptedExtractor
    manifest=json.loads((HERE/'examples/manifest.json').read_text())
    receipts=[]
    for case in manifest['cases']:
        origin=HERE/'examples'/case['name'];out=args.output/case['name'];out.mkdir()
        session=WorldSession(out/'world',ScriptedExtractor({}))
        snapshot=session.admit_ontology((origin/'source.ttl').read_text(),source_id='example:'+case['name'],
            context=case['context'],evaluation_time=case['evaluation_time'],
            inputs=json.loads((origin/'inputs.json').read_text()))
        save(out/'snapshot-01.json',snapshot)
        query=session.query_ontology();save(out/'query-01.json',query)
        kinds={r['kind'] for c in query['contexts'] for r in c['computations']}
        assert set(case['expected_kinds'])<=kinds,(case['name'],kinds)
        if case['name']=='core-defense':
            results={r['kind']:r for r in query['contexts'][0]['computations']}
            assert results['core_computation']['core']
            assert results['grounding_evidence']['role']=='spanning'
            assert results['health_evaluation']['faces'][0]['health']=='live'
            assert set(results['coverage_evaluation']['dimensions'])=={'break','liveness','grounding','assurance','selectivity'}
            assert results['coverage_evaluation']['verdict']['value']=='covered'
        if case['name']=='bounded-reconstruction':
            result=next(r for r in query['contexts'][0]['computations'] if r['kind']=='reconstruction')
            assert len(result['survivors'])==3 and result['enumeration_complete']
            assert [r['plausibility_score'] for r in result['survivors']]==['-2','-3','-11']
        if case['name']=='chain-evidence-risk':
            result=next(r for r in query['contexts'][0]['computations'] if r['kind']=='reconstruction')
            assert result['enumeration_complete'] and len(result['survivors'])==3
            assert [r['plausibility_score'] for r in result['survivors']]==['-1','-12','-1003']
            risks=[r['evidence_risk'] for r in result['survivors']]
            assert [r['status'] for r in risks]==['flagged','flagged','not-flagged-under-declared-scope']
            assert [[f['code'] for f in r['flags']] for r in risks]==[['high-fabricability'],['low-robustness'],[]]
            assert 'unrelatedEvidence' not in str(risks)
            assert result['eliminated']==[] and result['forced_records']==[]
        if case['name']=='placement-transfer':
            prefix='urn:required-set:test:'
            result=next(r for r in query['contexts'][0]['computations'] if r['input_id']==prefix+'coverageA')
            placements={p['component']:p for d in result['defenses'] for p in d['placements']}
            for component in ('a_clause','a_p','obs'):
                transfer=placements[prefix+component]['transfer']
                assert transfer['scope']=='class-wide' and transfer['status']=='established'
                assert transfer['result_records']==[prefix+'a',prefix+'b']
            assert placements[prefix+'variationClause']['transfer']['result_records']==[prefix+'a']
            assert placements[prefix+'unmodeledComponent']['transfer']['scope'] is None
        if case['name'].startswith('occurrence-'):
            result=next(r for r in query['contexts'][0]['computations'] if r['kind']=='occurrence_chain')
            assert len(result['compatibilities'])==1
            assert len(result['enabling'])==(1 if case['name']=='occurrence-enabling' else 0)
        for projection in case.get('projections',[]):
            save(out/('projection-'+projection['lens']+'.json'),session.project_ontology(projection))
        if 'advance_to' in case:
            next_snapshot=session.advance([],evaluation_time=case['advance_to'],checkpoint='example-advance')
            save(out/'snapshot-02.json',next_snapshot);save(out/'query-02.json',session.query_ontology())
            predicate='<https://maneuvercalculus.org/ontology/state/condition.satisfies>'
            satisfied=session.query_ontology(predicate=predicate)['triples']
            if case['name']=='state-consumption':assert not satisfied
            if case['name']=='state-threading':assert [r['triple'][0] for r in satisfied]==['<urn:integration:fact2>']
        command=[sys.executable,'-B',str(Path(__file__).resolve()),'--replay',str(out.resolve())]
        replay_env=os.environ.copy()
        replay_env['PYTHONHASHSEED']='5' if os.environ.get('PYTHONHASHSEED')!='5' else '1'
        completed=subprocess.run(command,env=replay_env,capture_output=True,text=True)
        (out/'fresh-process-replay.log').write_text(completed.stdout+completed.stderr)
        if completed.returncode:raise RuntimeError('fresh-process replay failed: '+case['name'])
        receipts.append({'case':case['name'],'passed':True,'fresh_process_replay':True,
            'compile_hash_seed':os.environ.get('PYTHONHASHSEED','random'),
            'replay_hash_seed':replay_env['PYTHONHASHSEED'],
            'input_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(origin.iterdir())}})
        save(args.output/'receipt.json',{'cases':receipts})
        print('PASS',case['name'],flush=True)


if __name__=='__main__':main()
