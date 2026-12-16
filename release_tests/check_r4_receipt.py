"""Independent equality audit for Release 4 (0.1.3a4). No ontology imports."""
from pathlib import Path
from collections import Counter,defaultdict
import json,gzip,csv,re,hashlib,itertools
import sys
if not __debug__:
 raise RuntimeError('This independent audit requires assertions')
if len(sys.argv) != 3:
 raise SystemExit('usage: check_r4_receipt.py EXPORT_DIR NATIVE.json.gz')
base=Path(sys.argv[1])
def unique(pairs):
 assert len(dict(pairs))==len(pairs)
 return dict(pairs)
def load(f):return json.loads((base/f).read_bytes(),object_pairs_hook=unique)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())
ov,reg,render,summary,readings,identity=map(load,['overlay.json','registry.json','rendered.json','summary.json','readings.json','profile.json'])
su=summary['comparison']
p=Path(sys.argv[2])
n=json.loads(gzip.decompress(p.read_bytes()),object_pairs_hook=unique)
c,=n['contexts']
D=digest(ov)
assert D=='a17a0399a44913f409ff5a0380663f9cfa402f1d0a21676fd167d37b7cdcecff'
ns='urn:mc:atlas:conditions:1:'
ctx=ns+'overlay:'+D
review=ns+'review:'+D
R=ov['records']
assert summary['schema']=='mc-enterprise-typed/4'
assert ov['revision']==summary['revision']=='r4-20261215-2'
assert summary['profile']==identity['profile']
assert identity['profile']['digest']=='d967b1ae37e738937cfb9abfcaf0ef8e00af76e8961b9d89dcf626e4a1c4b612'
assert len(R)==summary['records']==364 and len(reg)==summary['variables']==587
assert readings['library']==readings['targets']==sorted(R)
assert readings['summary']==su and su['ordered_pairs']==len(R)**2==132496
assert summary['availability']=='undetermined' and summary['occurrence']=='unassessed'
assert n['validation']['conforms'] is c['validation']['conforms'] is True
assert not any(c['validation'][k] for k in ['results','owl_inconsistencies'])
assert c['context']==ctx and summary['overlay_sha256']==D
assert n['profile']==identity['profile'] and n['compiler']==identity['compiler'] and n['implementation_sha256']==identity['implementation']
assert all(z['context']==ctx and z['source_events']==[ctx] and z.get('profile',n['profile'])==n['profile'] for z in c['receipts'])
assert n['receipts']==[{'context':ctx,'count':len(c['receipts'])}]
assert n['status']=='qualified-source-graph' and not n['full_ontology_verified']
print('context',ctx,'gzip digest',sha(p.read_bytes()))
assert len(c['computations'])==len(c['qualifications'])==len(R)
for group in ('computations','qualifications'):
 assert {row['record'] for row in c[group]}=={ns+'record:'+name for name in R}
 for row in c[group]:
  assert row['source_events']==[ctx] and row['claim']==review and row['input_id']==row['record'].replace(':record:',':incomplete:')
  if group=='computations':
   assert row['context']==ctx and row['availability']=='undetermined' and row['status']=='possibly-incomplete'
  else:assert row['code']=='preconditions-possibly-incomplete'
def ob(k):return '<https://maneuvercalculus.org/ontology/'+k+'>'
def here(k):return '<'+ns+k+'>'
def add(s,p,o):A.add((s,ob(p) if p else '<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>',o))
def declare(k,t):
 s=here(k)
 add(s,None,ob(t))
 return s
def asrt(s):add(s,'provenance/kind',ob('provenance/kind.asserted'))
A=set()
scope=declare('review:'+D,'context/Scope')
add(scope,'context/scope.kind',ob('context/scope.kind.completeness_claim'))
for k in ov['primitives']:declare('primitive:'+k,'maneuver/Primitive')
for k in ov['roles']:declare('role:'+k,'state/Role')
assert set(reg)==set(ov['variables'])
words=defaultdict(list)
aliases=defaultdict(set)
norm=lambda w:re.sub(r'[^a-z0-9]','',w.casefold())
for k,v in ov['variables'].items():
 assert reg[k]['domain']==v
 for value,text in reg[k]['text'].items():words[norm(text)].append((k,value))
 for name in reg[k]['aliases']+[k]:aliases[norm(name)].add(k)
 var=declare('variable:'+k,'state/Variable')
 add(var,'state/variable.origin',ob('state/origin.'+v['origin']))
 add(var,'state/variable.order_kind',ob('state/order.kind.'+v['kind']))
 val={e:declare('value:'+k+':'+e,'state/Value')for e in v['values']}
 for e,t in val.items():add(var,'state/variable.admits_value',t)
 for a,b in v['covers']:add(val[a],'state/order.asserted_'+v['kind'],val[b])
print('word and alias collisions',len(words),[v for v in words.values()if len(v)>1],[v for v in aliases.values()if len(v)>1])
assert len(words)==sum(len(r['text'])for r in reg.values())
uses=defaultdict(list)
slots={};group=defaultdict(set);sigs=defaultdict(list);recs={};rowkeys=defaultdict(list)
for k,row in R.items():
 rec=declare('record:'+k,'maneuver/Record')
 recs[k]=rec
 asrt(rec)
 add(scope,'context/scope.member',rec)
 for primitive in row['m']:add(rec,'maneuver/record.composes_primitive',here('primitive:'+primitive))
 sig=[tuple(sorted(row['m']))]
 for side in 'PQ':
  text=[]
  sig.append(tuple(sorted(digest(q)for q in row[side])))
  for q in row[side]:
   assert q['operator']=='equals'
   var,value,role=q['variable'],q['value'],q['role']
   key=k+':'+side+':'+digest(q)
   pat=declare('pattern:'+key,'state/ConditionPattern')
   clause=declare('clause:'+key,'state/clause.Clause')
   asrt(clause)
   add(rec,'maneuver/record.'+('pre' if side=='P' else 'post')+'condition_clause',clause)
   add(clause,'state/clause.pattern',pat)
   add(pat,'state/pattern.variable',here('variable:'+var))
   add(pat,'state/pattern.required_value',here('value:'+var+':'+value))
   add(pat,'state/pattern.role',here('role:'+role))
   add(pat,'state/pattern.operator',ob('state/operator.equals'))
   slots[pat]=(k,side,var,value,role)
   rowkeys[k,side].append(pat)
   group[var,value].add(pat)
   uses[var].append([k,side,role,value])
   text.append(reg[var]['text'][value])
  assert text==render[k][side]
 sigs[tuple(sig)].append(k)
assert len(sigs)==len(R)==len(render)
assert set(uses)==set(reg)
for var,u in uses.items():
 assert sorted(u)==sorted(reg[var]['uses'])
 assert set(reg[var]['text'])=={x[3]for x in u}
print('asserted expected/actual',len(A),len(c['asserted']))
actual=set(map(tuple,c['asserted']))
assert len(actual)==len(c['asserted']) and A==actual,(list(A-actual)[:1],list(actual-A)[:1])
def relation(t):
 raw=[(a,b)for a,p,b in c['derived']if p==ob(t)]
 assert len(raw)==len(set(raw))
 return set(raw)
patterns={(left,right)for equal in group.values()for left in equal for right in equal}
assert patterns==relation('state/pattern.establishes') and len(patterns)==1910
print('pattern comparison',Counter((slots[a][1],slots[b][1])for a,b in patterns))
w={(a,b)for a,b in patterns if slots[a][1]=='Q' and slots[b][1]=='P'}
edges={(slots[a][0],slots[b][0])for a,b in w}
assert len(w)==su['witnesses']==159 and len(edges)==su['contributions']==158
assert {(recs[a],recs[b])for a,b in edges}==relation('maneuver/record.can_unlock')
assert {(v,v)for v in recs.values()}==relation('maneuver/record.canonical_representative')
possible=set()
for k1,k2 in itertools.product(R,repeat=2):
 if any(slots[q][2:4]==slots[req][2:4]for q in rowkeys[k1,'Q']for req in rowkeys[k2,'P']):possible.add((k1,k2))
assert edges==possible
print('positive edges',len(edges),'self',[(a,b)for a,b in edges if a==b],'other-role',sum(slots[a][4]!=slots[b][4]for a,b in w))
compared={(r['earlier'],r['later']):r for r in readings['shared_variable_pairs']}
assert len(compared)==len(readings['shared_variable_pairs'])
mixed=set()
conflicts=set()
for a,b in itertools.product(R,repeat=2):
 qs,ps=rowkeys[a,'Q'],rowkeys[b,'P']
 shared={(q,t) for q in qs for t in ps if slots[q][2]==slots[t][2]}
 if not shared:
  assert (a,b) not in compared
  continue
 entry=compared[a,b]
 assert entry['canUnlock']==((a,b) in edges)
 assert entry['availability']=='undetermined' and entry['occurrence']=='unassessed'
 assert entry['causation']=='not-evaluated'
 assert len(entry['conditions'])==len(ps)
 hit={t for q,t in shared if (q,t) in w}
 clash={t for q,t in shared if (q,t) not in w}
 assert not hit & clash
 assert entry['remaining']==['P'+str(i) for i,p in enumerate(ps) if p not in hit]
 assert entry['conflicts']==['P'+str(i) for i,p in enumerate(ps) if p in clash]
 if clash: conflicts.add((a,b))
 if hit and clash: mixed.add((a,b))
 for i,(t,reading) in enumerate(zip(ps,entry['conditions'])):
  assert reading['clause']=='P'+str(i)
  assert reading['requirement']==R[b]['P'][i]
  assert reading['status']==('satisfied' if t in hit else 'contradicted' if t in clash else 'unresolved')
  assert [item['clause']for item in reading['comparisons']]==['Q'+str(j)for j,q in enumerate(qs)if (q,t)in shared]
  for item in reading['comparisons']:
   j=int(item['clause'][1:])
   assert item['effect']==R[a]['Q'][j]
   assert item['type_witness']==((qs[j],t) in w)
   assert item['status']==('satisfied' if (qs[j],t) in w else 'contradicted')
assert len(conflicts)==su['conflicting_pairs']==60
assert len(mixed)==su['mixed_pairs']==1 and mixed=={('create-paused-process','suspend-process')}
assert len(compared)==217 and set(compared)==edges|conflicts
with (Path(__file__).parent/'mapping/tests/r4-pairs.tsv').open(encoding='utf8') as f:
 panel=list(csv.reader(f,delimiter='\t'))
assert len(panel)==62
for a,b,result,why in panel:
 assert a in R and b in R and result in ('0','1')
 assert ((a,b) in edges)==bool(int(result)),why
P={x for x in slots if slots[x][1]=='P'}
covered={b for a,b in w}
assert len(P)==su['requirements']==430 and len(covered)==su['supplied']==99
assert len(slots)-len(P)==372
print('PASS 62 fixtures, 132496 pairs, 158 contributions, 159 witnesses, 60 conflict pairs, 1 mixed')
rules={r['rule']:list(map(tuple,r['output']))for r in c['receipts'] if 'output'in r}
for rule,rel,pairs in (
 ('r-c4-1-establishes','state/pattern.establishes',{(a,b)for a,b in patterns if a!=b}),
 ('spec-6.1-reflexive-establishment','state/pattern.establishes',{(u,u)for u in slots}),
 ('r-c2-4-canonical-maneuver','maneuver/record.canonical_representative',{(u,u)for u in recs.values()}),
 ('r-c4-2-canunlock','maneuver/record.can_unlock',{(recs[a],recs[b])for a,b in edges})):
 assert Counter(rules[rule])==Counter((a,ob(rel),b)for a,b in pairs)
other={p for p in P-covered if any(slots[q][1]=='Q'and slots[q][2]==slots[p][2]for q in slots)}
assert len(other)==su['other_values_only']==19 and len(P-covered-other)==312
requirements={(row['record'],row['clause']):row for row in readings['requirements']}
assert len(requirements)==len(readings['requirements'])==len(P)
classes=Counter()
for record in R:
 for i,pat in enumerate(rowkeys[record,'P']):
  row=requirements[record,'P'+str(i)]
  var=slots[pat][2]
  origin=ov['variables'][var]['origin']
  suppliers=sorted({slots[q][0]for q,p in w if p==pat})
  assert row['condition']==R[record]['P'][i] and row['origin']==origin
  assert row['suppliers']==suppliers and row['other_values_only']==(pat in other)
  if origin=='defender':
   reading='contested' if suppliers else 'hardening-absence'
  else:
   reading='composable' if suppliers else 'ambient'
  assert row['reading']==reading and row['disposition']=='undetermined'
  classes[reading]+=1
assert dict(classes)==su['readings']=={'composable':96,'ambient':270,'contested':3,'hardening-absence':61}
print('Unmatched P slots with another value only',len(other))
print('PASS rules and gaps')
