"""Byte-pinned ontology assets and source-backed baseline/alpha reconciliation."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path

from rdflib import BNode, Graph, Literal, URIRef
from rdflib.namespace import RDF, RDFS, OWL, SH
from rdflib.compare import to_canonical_graph

from . import ONTOLOGY_CORE_VERSION

SOURCES = Path(__file__).with_name('sources')
BASE = 'https://maneuvercalculus.org/ontology/core#'
ROOT = 'https://maneuvercalculus.org/ontology/'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def locked_profile():
    raw = (SOURCES / 'manifest.json').read_bytes()
    manifest = json.loads(raw)
    for name, expected in manifest['files'].items():
        path = SOURCES / name
        if not path.is_file() or sha(path.read_bytes()) != expected:
            raise ValueError('ontology source lock mismatch: ' + name)
    return {'id': manifest['target'], 'digest': sha(raw)}


def rows(graph):
    return sorted([s.n3(), p.n3(), o.n3()] for s, p, o in to_canonical_graph(graph))


def graph_digest(graph):
    return sha(json.dumps(rows(graph), separators=(',', ':')).encode())


def copy_graph(graph):
    result = Graph()
    for t in graph:
        result.add(t)
    return result


class Package:
    def __init__(self):
        self.profile = locked_profile()
        mapping = json.loads((SOURCES / 'alpha2/registry/all-iri-map.json').read_text())
        self.mapping = {URIRef(r['legacy_iri']): URIRef(r['canonical_iri'])
                        for r in mapping['terms'] if r.get('legacy_iri')}
        # Alpha.2 explicitly preserves this alpha.1 concept identity (CHG-026).
        self.mapping[URIRef(ROOT + 'context/Evaluation')] = URIRef(ROOT + 'context/EvaluationContext')
        self.core = Graph()
        for name in ['formal-axioms.nt', 'extension-axioms.nt']:
            self.core.parse(SOURCES / 'alpha2/registry' / name, format='nt')
        self.shapes = Graph().parse(SOURCES / 'alpha2/registry/validation-axioms.nt', format='nt')
        baseline = Graph().parse(SOURCES / 'baseline/mc.ttl', format='turtle')
        shapes = Graph().parse(SOURCES / 'baseline/shapes.shacl.ttl', format='turtle')
        # Final foundation row 50: alpha.2's rc2 source lacks this optional edge.
        # No 0.5 name was ratified: preserve its canonical 0.4 IRI.
        posture = URIRef(BASE + 'postureCompletenessClaim')
        for triple in baseline.triples((posture, None, None)):
            self.core.add(tuple(self.migrate_node(n) for n in triple))
        # Final row 48 already settled the deployment relation as many-to-many.
        # Alpha's rc2-era comment still calls that decision open. Preserve source
        # bytes while using the final foundation's annotation in the merged view.
        deploys = URIRef(BASE + 'deploysDefender')
        canonical_deploys = self.migrate_node(deploys)
        self.core.remove((canonical_deploys, RDFS.comment, None))
        for comment in baseline.objects(deploys, RDFS.comment):
            self.core.add((canonical_deploys, RDFS.comment, comment))
        # Trace metadata for the retained baseline concept, not a new alpha name
        # or an assertion that it was present in the 632-entry alpha registry.
        for name, value in [('concept_id', str(posture)),
                            ('qualified_name', 'mc:postureCompletenessClaim'),
                            ('target_release', '0.4.20.2')]:
            self.core.add((posture, URIRef(ROOT + 'meta/' + name), Literal(value)))
        # Final foundation row 52: carry its exact clause cardinality shape.
        todo, seen = [URIRef(BASE + 'ClausePatternCardinalityShape')], set()
        while todo:
            subject = todo.pop()
            if subject in seen:
                continue
            seen.add(subject)
            for triple in shapes.triples((subject, None, None)):
                self.shapes.add(tuple(self.migrate_node(n) for n in triple))
                if isinstance(triple[2], BNode):
                    todo.append(triple[2])
        self.known = {n for t in self.core for n in t if isinstance(n, URIRef)}
        self.known.update(n for t in self.shapes for n in t if isinstance(n, URIRef))
        self.known.update(self.mapping)
        self.known.update(self.mapping.values())
        kind = URIRef(ROOT + 'provenance/relation_kind')
        self.derived_only = set(self.core.subjects(kind, URIRef(ROOT + 'provenance/kind.derived')))
        self.context_properties = set(self.core.subjects(RDFS.range, URIRef(ROOT + 'context/StateContext')))

    def migrate_node(self, node):
        return self.mapping.get(node, node)

    def migrate(self, graph):
        result = Graph()
        for triple in graph:
            result.add(tuple(self.migrate_node(n) for n in triple))
        return result


@lru_cache(maxsize=1)
def package():
    return Package()
