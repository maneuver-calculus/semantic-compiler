"""Audit exact example outcomes, including intentional rejections and advisory-only tests.

Run against the JSON output of mc_ontology.conformance. Optionally pass the
original 0.1.1a4 result as the second argument to compare unchanged examples.
"""
from collections import Counter
from pathlib import Path
import json
import sys

TARGETS = {
    'V-C7-1': ('r-c7-1-profile-bounds-record','Violation','profile_bounds_record',['rec_c71']),
    'V-C7-2': ('r-fin-4-states-separable','Info','states_separable',['rec_config','rec_design']),
    'V-C8-7': ('r-c8-6-completeness-claim-should','Info','forced_relativity',['ff1']),
    'V-FIN-1': ('r-fin-1-collapse-semantic-match','Violation','collapse_declared',['proj']),
    'V-FIN-2': ('r-fin-2-projection-no-silent-drop','Info','projection_no_silent_drop',['proj2']),
    'V-FIN-3': ('r-fin-3-projection-order-declared','Info','projection_order_declared',['proj3']),
}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def check_target(name, observed):
    rule, severity, shape, nodes = TARGETS[name]
    output, = [item['output'] for item in observed['receipts'] if item.get('rule')==rule]
    shacl = '<http://www.w3.org/ns/shacl#'
    severity = shacl+severity+'>'
    shape = '<https://maneuvercalculus.org/ontology/validation/shape.'+shape+'>'
    focus = sorted('<https://maneuvercalculus.org/conformance#'+node+'>' for node in nodes)
    matches = [row['focus'][0] for row in observed['validation']['results']
               if row['severity']==[severity] and row['shape']==[shape]]
    require(sorted(matches)==focus, name+' validation mismatch')
    subjects = {s for s,p,o in output if p==shacl+'sourceShape>' and o==shape}
    emitted = [o for s,p,o in output if p==shacl+'focusNode>' and s in subjects]
    require(len(subjects)==len(nodes) and sorted(emitted)==focus and
            all([subject,shacl+'resultSeverity>',severity] in output for subject in subjects),
            name+' rule emission mismatch')
    return dict(rule=rule,severity=severity,shape=shape,focus=focus)


def audit(report, prior=None):
    require(report['passed'] and report['profile']['digest']==
            'd967b1ae37e738937cfb9abfcaf0ef8e00af76e8961b9d89dcf626e4a1c4b612', 'wrong result')
    rows = {}
    if prior:
        require(prior['profile']['digest']=='f1a2c0b130fa473a75f5cbc40d54894dbf3de6f5cb498c54cc0913a8d91565ec'
                and prior['implementation_sha256']==report['implementation_sha256'], 'wrong parent')
        baseline={v['name']:v for v in prior['baseline']['vectors']}
        require([v['name'] for v in baseline.values() if not v['active_passed']]==['V-C3-1'], 'parent baseline')
        alpha={v['name']:v for v in prior['alpha2']['fixtures']}
        require({k for k,v in alpha.items() if not v['passed']}==
                {'generalized-positive.ttl','legacy-unary.ttl','legacy-promoted.ttl'},'parent alpha')
    for vector in report['baseline']['vectors']:
        name=vector['name']
        src=vector['source_expectation']
        obs=vector['observed']
        val=obs['validation']
        counts=Counter(s.rsplit('#',1)[1][:-1] for r in val['results'] for s in r['severity'])
        require(vector['active_passed'] and all(t['passed'] for t in vector['active_checks']+vector['pending_checks']),name)
        if prior:
            require(src==baseline[name]['source_expectation'],name+' changed expectation')
            if name!='V-C3-1':
                original=baseline[name]['observed']
                require({k:v for k,v in obs.items() if k!='receipts'}==
                        {k:v for k,v in original.items() if k!='receipts'},name+' behavior change')
        rows[name]=dict(clauses=src['_meta']['clauses'],active=len(vector['active_checks']),
                        pending=len(vector['pending_checks']),expected_conforms=src.get('conforms'),
                        observed_conforms=val['conforms'],diagnostics=dict(counts),
                        target=check_target(name,obs) if name in TARGETS else None)
    require(len(rows)==20 and TARGETS.keys()<=rows.keys() and
            {k for k,v in rows.items() if not v['observed_conforms']}==
            {'V-C7-1','V-C7-2','V-FIN-1','V-FIN-2','V-FIN-3'},'unexpected cases')
    cases=report['alpha2']['fixtures']
    require(len(cases)==5 and all(x['passed'] for x in cases),'alpha results')
    if prior:
        for x in cases:
            y=alpha[x['name']]
            require(x['expected_conforms']==y['expected_conforms'],'changed alpha expectation')
            if y['passed']:
                require({k:v for k,v in x.items() if k!='elapsed_seconds'}==
                        {k:v for k,v in y.items() if k!='elapsed_seconds'},'changed control')
    return dict(status='PASS',profile=report['profile'],prior_compared=bool(prior),
                implementation_files=len(report['implementation_sha256']),vectors=rows,
                alpha={x['name']:x['conforms'] for x in cases})


if __name__=='__main__':
    print(json.dumps(audit(*(json.loads(Path(p).read_bytes()) for p in sys.argv[1:])),indent=2))
