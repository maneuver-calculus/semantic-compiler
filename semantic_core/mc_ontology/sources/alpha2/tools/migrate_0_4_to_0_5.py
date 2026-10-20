#!/usr/bin/env python3
"""Rewrite 0.4.20.2 core# IRIs into 0.5.0-alpha.2 structured IRIs.

The migration follows the explicit registry and also rewrites IRIs embedded in
SHACL executable query literals (`sh:select`, `sh:ask`, `sh:construct`). It is
still an IRI migration only: it does not invent generalized coordinate bindings
or assert semantic equivalence beyond the compatibility contract.
"""
import argparse,json,re
from pathlib import Path
from rdflib import Graph,Dataset,URIRef,Literal,BNode
from rdflib.collection import Collection
from rdflib.namespace import RDF,RDFS,OWL,SH
ROOT=Path(__file__).resolve().parents[1]
LEGACY='https://maneuvercalculus.org/ontology/core#'
TOKEN=re.compile(r'(?<![A-Za-z0-9_])mc:([A-Za-z_][A-Za-z0-9_]*)')
def rewrite_query(text,m):
    bys={str(k):str(v) for k,v in m.items()}
    for old,new in sorted(bys.items(),key=lambda kv:len(kv[0]),reverse=True): text=text.replace(old,new)
    def repl(mt):
        old=URIRef(LEGACY+mt.group(1)); return f'<{m[old]}>' if old in m else mt.group(0)
    text=TOKEN.sub(repl,text)
    text=re.sub(r'(?mi)^\s*PREFIX\s+mc:\s*<https://maneuvercalculus\.org/ontology/core#>\s*\r?\n?','',text)
    return text
def rewrite_graph(src,m):
    out=Graph(); f=lambda x:m.get(x,x) if isinstance(x,URIRef) else x
    for s,p,o in src:
        s2,p2,o2=f(s),f(p),f(o)
        if isinstance(o,Literal) and p in {SH.select,SH.ask,SH.construct}:
            txt=rewrite_query(str(o),m)
            # Namespace-wide selection in the legacy TraceAnnotation target is not
            # a term IRI and therefore cannot be handled by the term map. Move it
            # to the structured ontology base and exclude support namespaces.
            txt=txt.replace('FILTER(STRSTARTS(STR(?this), "'+LEGACY+'"))',
                'FILTER(STRSTARTS(STR(?this), "https://maneuvercalculus.org/ontology/"))\n  FILTER(!STRSTARTS(STR(?this), "https://maneuvercalculus.org/ontology/validation/"))\n  FILTER(!STRSTARTS(STR(?this), "https://maneuvercalculus.org/ontology/terminology/"))')
            if o.language: o2=Literal(txt,lang=o.language)
            elif o.datatype: o2=Literal(txt,datatype=o.datatype)
            else: o2=Literal(txt)
        out.add((s2,p2,o2))
    # The 0.4 trace shape encodes release-specific revision/corpus constants. 0.5
    # uses stable registry identity + provenance instead, so migrate this shape's
    # contract explicitly rather than carrying a stale hard pin forward.
    trace=URIRef('https://maneuvercalculus.org/ontology/validation/shape.trace_annotation')
    if (trace,RDF.type,SH.NodeShape) in out:
        front=[o for o in out.objects(trace,None) if isinstance(o,BNode)]; seen=set(front)
        while front:
            b=front.pop()
            for _,_,o in list(out.triples((b,None,None))):
                if isinstance(o,BNode) and o not in seen: seen.add(o); front.append(o)
        for b in seen:
            for t in list(out.triples((b,None,None))): out.remove(t)
        for t in list(out.triples((trace,None,None))): out.remove(t)
        out.add((trace,RDF.type,SH.NodeShape))
        out.add((trace,RDFS.comment,Literal('0.5 registry identity/provenance contract: semantic declarations carry stable concept identity and either inherited clause provenance or an explicit semantic-decision reference.')))
        target=BNode(); out.add((trace,SH.target,target)); out.add((target,RDF.type,SH.SPARQLTarget))
        query=('SELECT ?this WHERE {\n'
               '  VALUES ?type { <http://www.w3.org/2002/07/owl#Class> <http://www.w3.org/2002/07/owl#ObjectProperty> <http://www.w3.org/2002/07/owl#DatatypeProperty> <http://www.w3.org/2002/07/owl#AnnotationProperty> }\n'
               '  ?this a ?type .\n'
               '  FILTER(STRSTARTS(STR(?this), "https://maneuvercalculus.org/ontology/"))\n'
               '  FILTER(!STRSTARTS(STR(?this), "https://maneuvercalculus.org/ontology/validation/"))\n'
               '  FILTER(!STRSTARTS(STR(?this), "https://maneuvercalculus.org/ontology/terminology/"))\n'
               '}')
        out.add((target,SH.select,Literal(query)))
        for path in [URIRef('https://maneuvercalculus.org/ontology/meta/concept_id'),URIRef('https://maneuvercalculus.org/ontology/meta/qualified_name'),URIRef('https://maneuvercalculus.org/ontology/meta/target_release')]:
            b=BNode(); out.add((trace,SH.property,b)); out.add((b,SH.path,path)); out.add((b,SH.minCount,Literal(1))); out.add((b,SH.maxCount,Literal(1)))
        a=BNode(); out.add((a,SH.path,URIRef('https://maneuvercalculus.org/ontology/meta/traces_to_clause'))); out.add((a,SH.minCount,Literal(1)))
        d=BNode(); out.add((d,SH.path,URIRef('https://maneuvercalculus.org/ontology/meta/semantic_decision'))); out.add((d,SH.minCount,Literal(1)))
        head=BNode(); Collection(out,head,[a,d]); out.add((trace,SH['or'],head))
    return out
def main():
 p=argparse.ArgumentParser(); p.add_argument('input'); p.add_argument('output'); p.add_argument('--format',default=None); p.add_argument('--registry',default=str(ROOT/'registry/all-iri-map.json')); a=p.parse_args()
 reg=json.loads(Path(a.registry).read_text())
 m={URIRef(x['legacy_iri']):URIRef(x['canonical_iri']) for x in reg['terms'] if x.get('legacy_iri')}
 ext=Path(a.input).suffix.lower(); fmt=a.format or {'.ttl':'turtle','.trig':'trig','.nt':'nt','.jsonld':'json-ld','.json':'json-ld'}.get(ext,'turtle')
 f=lambda x:m.get(x,x) if isinstance(x,URIRef) else x
 if fmt=='trig':
  src=Dataset(); src.parse(a.input,format='trig'); out=Dataset()
  for s,p,o,c in src.quads((None,None,None,None)): out.add((f(s),f(p),f(o),f(c)))
  out.serialize(a.output,format='trig')
 else:
  src=Graph().parse(a.input,format=fmt); rewrite_graph(src,m).serialize(a.output,format=fmt)
if __name__=='__main__': main()
