#!/usr/bin/env python3
"""Explicitly project named legacy unary ConditionState/ConditionPattern records into the generalized 0.5 coordinate representation.
No anonymous node is silently skolemized: anonymous legacy records are reported and left unchanged.
"""
import argparse,hashlib,json
from pathlib import Path
from rdflib import Graph,Dataset,URIRef,BNode,Literal,Namespace
from rdflib.namespace import RDF,RDFS
BASE='https://maneuvercalculus.org/ontology/'
S=Namespace(BASE+'state/'); R=Namespace(BASE+'runtime/')
def hid(*xs): return hashlib.sha256('|'.join(map(str,xs)).encode()).hexdigest()[:24]
def promote_graph(g:Graph):
 report={'condition_states':0,'condition_patterns':0,'anonymous_skipped':[]}
 CS=S.ConditionState; CP=S.ConditionPattern; CF=S.CoordinateFact; CPT=S.CoordinatePattern; ARG=S['coordinate.Argument']; BIND=S['coordinate.ArgumentBinding']
 p_entity=S['condition.entity']; p_var=S['condition.variable']; p_val=S['condition.value']; p_pvar=S['pattern.variable']; p_prole=S['pattern.role']; p_op=S['pattern.operator']; p_req=S['pattern.required_value']
 p_carg=S['coordinate.argument']; p_fcoord=S['fact.coordinate']; p_fbind=S['fact.binding']; p_fval=S['fact.value']; p_pcoord=S['pattern.coordinate']; p_pbind=S['pattern.binding']; p_barg=S['binding.argument']; p_bentity=S['binding.entity']; p_brole=S['binding.role']
 def default_arg(var):
  a=URIRef('urn:mc:legacy-unary-argument:'+hid(var)); g.add((a,RDF.type,ARG)); g.add((a,RDFS.label,Literal('subject'))); g.add((var,p_carg,a)); return a
 for n in list(g.subjects(RDF.type,CS)):
  if not isinstance(n,URIRef): report['anonymous_skipped'].append(str(n)); continue
  var=g.value(n,p_var); ent=g.value(n,p_entity); val=g.value(n,p_val)
  if not all([var,ent,val]): continue
  a=default_arg(var); b=URIRef('urn:mc:legacy-unary-binding:'+hid(n,var,ent))
  g.add((n,RDF.type,CF)); g.add((n,p_fcoord,var)); g.add((n,p_fval,val)); g.add((n,p_fbind,b)); g.add((b,RDF.type,BIND)); g.add((b,p_barg,a)); g.add((b,p_bentity,ent)); report['condition_states']+=1
 for n in list(g.subjects(RDF.type,CP)):
  if not isinstance(n,URIRef): report['anonymous_skipped'].append(str(n)); continue
  var=g.value(n,p_pvar); role=g.value(n,p_prole)
  if not all([var,role]): continue
  a=default_arg(var); b=URIRef('urn:mc:legacy-unary-pattern-binding:'+hid(n,var,role))
  g.add((n,RDF.type,CPT)); g.add((n,p_pcoord,var)); g.add((n,p_pbind,b)); g.add((b,RDF.type,BIND)); g.add((b,p_barg,a)); g.add((b,p_brole,role)); report['condition_patterns']+=1
 return report
def main():
 p=argparse.ArgumentParser(); p.add_argument('input'); p.add_argument('output'); p.add_argument('--format',default=None); p.add_argument('--report'); a=p.parse_args(); fmt=a.format or {'.ttl':'turtle','.nt':'nt','.jsonld':'json-ld'}.get(Path(a.input).suffix.lower(),'turtle')
 g=Graph().parse(a.input,format=fmt); rep=promote_graph(g); g.serialize(a.output,format=fmt)
 if a.report: Path(a.report).write_text(json.dumps(rep,indent=2)+'\n')
 print(json.dumps(rep,indent=2))
if __name__=='__main__': main()
