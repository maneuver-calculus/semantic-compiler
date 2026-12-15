"""Keep the locked ontology invariant under source-induced OWL inference.

Literal input filtering is insufficient: an owl:sameAs alias to an RDFS/OWL
schema term can turn apparently ordinary source predicates into schema axioms.
Compare initial source closure with the pure locked TBox closure before running
rules. Instance equality remains available; sources cannot alter the schema
against which that equality and every subsequent conclusion are interpreted.
"""
from owlrl import DeductiveClosure, OWLRL_Semantics
from rdflib import BNode, Graph, Namespace, OWL, RDF, RDFS, URIRef


SH = Namespace('http://www.w3.org/ns/shacl#')
SCHEMA_TYPES = frozenset({
    RDFS.Class, RDFS.Datatype, RDF.Property, OWL.Class, OWL.ObjectProperty,
    OWL.DatatypeProperty, OWL.AnnotationProperty, OWL.FunctionalProperty,
    OWL.InverseFunctionalProperty, OWL.TransitiveProperty, OWL.SymmetricProperty,
    OWL.AsymmetricProperty, OWL.ReflexiveProperty, OWL.IrreflexiveProperty,
    OWL.Restriction, OWL.Ontology, SH.NodeShape, SH.PropertyShape,
})
SCHEMA_PREDICATES = frozenset({RDFS.subClassOf, RDFS.subPropertyOf, RDFS.domain, RDFS.range})
STANDARD_NAMESPACES = tuple(map(str, (RDF, RDFS, OWL, SH)))
REFLEXIVE_SCHEMA = frozenset({RDFS.subClassOf, RDFS.subPropertyOf,
                              OWL.equivalentClass, OWL.equivalentProperty})


def _invariants(pkg):
    cached = getattr(pkg, '_admission_invariants', None)
    if cached is not None:
        return cached
    base = Graph()
    for triple in pkg.core:
        base.add(triple)
    # OWL-RL normally emits standard datatype disjointness only for datatypes
    # occurring in literal values. Include the engine's full standard datatype
    # axioms in this source-independent reference so a newly used dateTime
    # literal is not mistaken for caller-authored schema. Keep this reference
    # separate from the runtime's ordinary pure-TBox output subtraction cache.
    DeductiveClosure(OWLRL_Semantics, datatype_axioms=True).expand(base)
    protected = {node for kind in SCHEMA_TYPES for node in base.subjects(RDF.type, kind)}
    # TBox list/restriction nodes and standard vocabulary are schema too. The
    # source guard does not assume that only MC-prefixed names define semantics.
    protected.update(node for triple in base for node in triple
                     if isinstance(node, BNode) or
                     (isinstance(node, URIRef) and str(node).startswith(STANDARD_NAMESPACES)))
    cached = base, frozenset(protected)
    pkg._admission_invariants = cached
    return cached


def validate_source_closure(authored: Graph, closed: Graph, pkg) -> None:
    """Reject source changes to schema in initial OWL closure, without mutation.

    ``authored`` is the canonical source graph; ``closed`` is its union with the
    package core after OWL-RL and before any compiler rule output. The existing
    literal-source and provenance gates still apply. This check is deliberately
    not run on historical rule-isolation fixtures or final derived graphs.
    """
    base, protected = _invariants(pkg)
    for triple in sorted(closed, key=lambda row: tuple(node.n3() for node in row)):
        if triple in base:
            continue
        subject, predicate, obj = triple
        if subject in protected:
            raise ValueError('source inference changes locked schema: ' + ' '.join(node.n3() for node in triple))
        schema_predicate = predicate in SCHEMA_PREDICATES or (
            str(predicate).startswith(str(OWL)) and predicate not in {OWL.sameAs, OWL.differentFrom})
        if schema_predicate:
            # OWL can materialize these harmless tautologies for a newly seen
            # domain class/property. They do not relate distinct schema names.
            if predicate in REFLEXIVE_SCHEMA and subject == obj:
                continue
            if predicate == RDFS.subClassOf and obj == OWL.Thing:
                continue
            raise ValueError('source inference introduces unlocked schema axiom: ' +
                             ' '.join(node.n3() for node in triple))


def instance_identity_map(graph: Graph) -> dict:
    """Map external sameAs instance names to deterministic representatives."""
    from .package import ROOT as MC_ROOT, package
    _, locked = _invariants(package())
    protected = set(locked)
    protected.update(node for kind in SCHEMA_TYPES for node in graph.subjects(RDF.type, kind))

    def eligible(node):
        return (isinstance(node, (URIRef, BNode)) and node not in protected and
                not (isinstance(node, URIRef) and str(node).startswith(
                    (MC_ROOT, *STANDARD_NAMESPACES))))

    parent = {}

    def find(node):
        parent.setdefault(node, node)
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    for left, right in graph.subject_objects(OWL.sameAs):
        if left == right or not eligible(left) or not eligible(right):
            continue
        left_root, right_root = find(left), find(right)
        if left_root != right_root:
            first, second = sorted((left_root, right_root), key=lambda node: node.n3())
            parent[second] = first
    return {node: find(node) for node in parent}


def validation_graph(graph: Graph) -> Graph:
    """Return an instance-identity quotient for structural validation only.

    OWL equality can expand a single semantic value to several equivalent RDF
    names. Counting those names as separate SHACL values would reject valid
    identities. Collapse only external instance identities in this temporary
    view; the caller retains the original graph for rules, output and receipts.
    Distinct objects without owl:sameAs remain distinct. Locked vocabulary and
    schema are never rewritten, even when the source has compatibility aliases.
    """
    replacements = instance_identity_map(graph)
    result = Graph()
    for triple in graph:
        result.add(tuple(replacements.get(node, node) for node in triple))
    return result
