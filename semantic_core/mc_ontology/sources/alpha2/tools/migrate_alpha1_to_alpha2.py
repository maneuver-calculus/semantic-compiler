#!/usr/bin/env python3
"""Migrate the only intentional alpha.1 canonical-IRI rename into alpha.2.
Other alpha.1 structured IRIs remain valid because their minted canonical IRIs did not change.
"""
import argparse
from rdflib import Graph,Dataset,URIRef
from pathlib import Path
OLD=URIRef('https://maneuvercalculus.org/ontology/context/Evaluation')
NEW=URIRef('https://maneuvercalculus.org/ontology/context/EvaluationContext')
def main():
 p=argparse.ArgumentParser(); p.add_argument('input'); p.add_argument('output'); p.add_argument('--format',default=None); a=p.parse_args()
 fmt=a.format or {'.ttl':'turtle','.trig':'trig','.nt':'nt','.jsonld':'json-ld','.json':'json-ld'}.get(Path(a.input).suffix.lower(),'turtle')
 f=lambda x: NEW if x==OLD else x
 if fmt=='trig':
  src=Dataset(); src.parse(a.input,format=fmt); out=Dataset()
  for s,p,o,c in src.quads((None,None,None,None)): out.add((f(s),f(p),f(o),f(c)))
  out.serialize(a.output,format=fmt)
 else:
  src=Graph().parse(a.input,format=fmt); out=Graph()
  for s,p,o in src: out.add((f(s),f(p),f(o)))
  out.serialize(a.output,format=fmt)
if __name__=='__main__': main()
