"""Supplement alpha.2 SHACL with its explicit coordinate prose constraints.

The caller supplies the OWL-closed instance/schema graph and also executes the
locked source SHACL. Those shapes remain responsible for cardinalities, types,
required fields, legacy alternatives, fact-context cardinality, and each
StateContext's single world. This module neither substitutes for that validation
nor adds a world/default-context, temporal resolution, or persistence policy.

Authorities in sources/alpha2:
* docs/STATE_MODEL.md §§1–3: one grounding mode; entity facts and Role patterns.
* review/decisions/SD-002-generalized-coordinate-model.md and registry terms
  MC5-000460/MC5-000463: bindings name the coordinate's argument by identity.
* review/decisions/SD-005-state-context-and-worlds.md: worlds remain distinct.

The source does not give an executable total-binding rule, duplicate-slot
resolution rule, context propagation rule, or n-ary satisfaction rule. We do not
derive these from argument positions, qualified-name paths, or legacy rules.
"""
from rdflib import Graph, Namespace, RDF


STATE = Namespace("https://maneuvercalculus.org/ontology/state/")

UNSPECIFIED_NARY_DERIVATION = (
    "MC 0.5.0-alpha.2 defines CoordinateFact/CoordinatePattern representation, "
    "but supplies no generalized satisfaction predicate or derivation rule. "
    "The inherited condition.satisfies rule retains its unary semantics."
)


def validate_coordinates(graph: Graph) -> None:
    """Raise ValueError for source-prose violations not reliably caught by SHACL.

    Does not mutate the graph. In particular, a valid legacy unary alternative
    must not hide a forbidden grounding mode in an additional generic binding.
    A standalone ArgumentBinding must not exploit the source sh:xone shape by
    supplying both modes while making one alternative fail its cardinality.
    """
    for binding in sorted(graph.subjects(RDF.type, STATE["coordinate.ArgumentBinding"]), key=str):
        if (any(graph.objects(binding, STATE["binding.entity"]))
                and any(graph.objects(binding, STATE["binding.role"]))):
            raise ValueError(
                f"Coordinate binding {binding} must use exactly one grounding mode "
                "(Entity or Role), not both [STATE_MODEL §1]."
            )

    for kind, required_mode, forbidden_mode in (
        ("fact", "entity", "role"),
        ("pattern", "role", "entity"),
    ):
        for subject in sorted(graph.subjects(RDF.type, STATE[f"Coordinate{kind.title()}"]), key=str):
            coordinates = set(graph.objects(subject, STATE[f"{kind}.coordinate"]))
            for binding in sorted(graph.objects(subject, STATE[f"{kind}.binding"]), key=str):
                if any(graph.objects(binding, STATE[f"binding.{forbidden_mode}"])):
                    raise ValueError(
                        f"Coordinate {kind} {subject} binding {binding} must use "
                        f"{required_mode} grounding [STATE_MODEL §1]."
                    )
                for argument in sorted(graph.objects(binding, STATE["binding.argument"]), key=str):
                    for coordinate in sorted(coordinates, key=str):
                        if (coordinate, STATE["coordinate.argument"], argument) not in graph:
                            raise ValueError(
                                f"Binding argument {argument} does not belong to coordinate "
                                f"{coordinate} on {subject}; position cannot substitute for "
                                "argument identity [SD-002; MC5-000460]."
                            )
