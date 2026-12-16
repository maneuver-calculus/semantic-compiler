# Historical verification only. Use the 0.1.2a4 environment and its original inputs.
"""Compare R4.0 and its fixture revision. Run with 0.1.2a4 installed.

Arguments are kit directories, each with mapping/ and evidence/native.json.gz.
The profile-bound chain is recomputed before excluding its digests from equality.
This comparison is intentionally limited to the R4 TYPE receipt format.
"""
import argparse
import ast
from gzip import open as read_gzip
from hashlib import sha256
import json
from pathlib import Path

from mc_ontology import SOURCES, locked_profile
from mc_atlas.typed import Reader
from mc_atlas.condition_readings import check_native

OLD = 'f1a2c0b130fa473a75f5cbc40d54894dbf3de6f5cb498c54cc0913a8d91565ec'
NEW = 'd967b1ae37e738937cfb9abfcaf0ef8e00af76e8961b9d89dcf626e4a1c4b612'
OVERLAY = '105b8228a264071f9808c0db8b6facad067685254e692311d07bc2ef48aade54'


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(raw):
    return sha256(raw).hexdigest()


def canonical(thing):
    return json.dumps(thing,sort_keys=True,separators=(',',':')).encode()


def load(path):
    return json.loads(path.read_bytes())


def validate_chains(data):
    """Check the exact rule sequence including rules with empty output."""
    engine = SOURCES.parent/'_engine'
    source = (engine/'runtime.py').read_bytes()
    require(sha(source)==data['implementation_sha256']['runtime.py'], 'implementation drift')
    constants = {stmt.targets[0].id:ast.literal_eval(stmt.value) for stmt in ast.parse(source).body
                 if isinstance(stmt,ast.Assign) and isinstance(stmt.targets[0],ast.Name)
                 and stmt.targets[0].id in ('DERIVATION_ORDER','CHECK_ORDER')}
    order = constants['DERIVATION_ORDER'] + constants['CHECK_ORDER']
    extra = 'spec-6.1-reflexive-establishment'
    order.insert(order.index('r-c4-1-establishes')+1, extra)
    ctx, = data['contexts']
    metadata, producer, *records = ctx['receipts']
    require(metadata['rule']=='owl-rl-and-source-shacl' and
            producer['rule']=='compiler-producer:precondition-completeness','unexpected producers')
    require(metadata['profile']==data['profile'],'inconsistent source identity')
    graph = sha(canonical(ctx['asserted']))
    require(graph==metadata['input_graph_digest'],'input graph drift')
    premise = sha(json.dumps(dict(profile=data['profile'],input=graph),sort_keys=True).encode())
    sealed = {}
    for name in order:
        code = engine/'establishment.py' if name==extra else SOURCES/'alpha2/registry/rules'/(name+'.rq')
        code_digest = sha(code.read_bytes())
        output = []
        if records and records[0]['rule']==name:
            record = records.pop(0)
            require(record['premise_chain_digest']==premise,'broken premise chain '+name)
            require(record.get('rule_sha256',record.get('implementation_sha256'))==code_digest,
                    'producer mismatch '+name)
            output = record['output']
            sealed[name]=premise
        premise=sha((premise+code_digest+sha(canonical(output))).encode())
    require(not records and len(sealed)==5,'unexpected rule set')
    return sealed


def semantic_payload(data):
    # The only allowed differences are the two profile fields and their five seals.
    seals = validate_chains(data)
    del data['profile']
    receipts = data['contexts'][0]['receipts']
    del receipts[0]['profile']
    for record in receipts[2:]:
        del record['premise_chain_digest']
    return sha(canonical(data)),seals


def receipt(path):
    with read_gzip(path,'rb') as f:
        return json.load(f)


def compare(previous,current):
    old = previous/'mapping'
    new = current/'mapping'
    reader = Reader()
    summary = reader.verify()
    require(summary==load(new/'summary.json') and summary['overlay_sha256']==OVERLAY,'wrong mapping')
    new_id = reader.data('profile.json')
    old_id = load(old/'profile.json')
    require(new_id==load(new/'profile.json') and new_id['profile']==locked_profile()
            and new_id['profile']['digest']==NEW and old_id['profile']['digest']==OLD,
            'wrong profiles')
    require(dict(old_id,profile=new_id['profile'])==new_id, 'compiler implementation changed')
    hashes = []
    for root in (old,new):
        inventory=load(root/'export-hashes.json')
        require(len(inventory)==15 and all(sha((root/name).read_bytes())==v for name,v in inventory.items()),
                'bad export hashes')
        hashes.append(inventory)
    require(hashes[0].keys()==hashes[1].keys(), 'inventory drift')
    unchanged = sorted(k for k,v in hashes[0].items() if hashes[1][k]==v)
    require(hashes[0].keys()-set(unchanged)=={'authoring.json','summary.json','profile.json','integrity.json'},
            'unexpected asset drift')
    require(dict(load(old/'authoring.json'),distribution='0.1.2a4')==load(new/'authoring.json'),
            'authoring decisions changed')
    require(dict(load(old/'summary.json'),profile=new_id['profile'])==summary,'mapping summary changed')
    doc=reader.data('overlay.json')
    paths=[base/'evidence/native.json.gz' for base in (previous,current)]
    a,b=map(receipt,paths)
    x,y=check_native(doc,a,old_id), check_native(doc,b,new_id)
    require(dict(x,profile=new_id['profile'])==y,'native results changed')
    context=b['contexts'][0]
    require(context['asserted']==a['contexts'][0]['asserted'] and context['derived']==a['contexts'][0]['derived'],
            'RDF graph drift')
    h1,prior=semantic_payload(a)
    h2,seals=semantic_payload(b)
    require(h1==h2 and a==b,'semantic result changed')
    require(prior.keys()==seals.keys() and all(seals[k]!=prior[k] for k in prior),'expected new profile seals')
    return dict(status='PASS',old_profile=old_id['profile'],new_profile=new_id['profile'],
                receipts_sha256=[sha(p.read_bytes()) for p in paths],overlay_sha256=OVERLAY,
                identical_export_files=unchanged,comparison=summary['comparison'],
                asserted=len(context['asserted']),derived=len(context['derived']),
                undetermined=y['undetermined'],validation=y['conforms'],
                changed_fields=['profile','contexts[0].receipts[0].profile',
                                'contexts[0].receipts[2:7].premise_chain_digest'],
                regenerated_and_verified_seals=list(seals),all_other_receipt_fields_equal=True,
                compared_payload_sha256=h1,full_ontology_verified=y['full_ontology_verified'])


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('previous',type=Path)
    args.add_argument('current',type=Path)
    options=args.parse_args()
    print(json.dumps(compare(options.previous,options.current),indent=2))
