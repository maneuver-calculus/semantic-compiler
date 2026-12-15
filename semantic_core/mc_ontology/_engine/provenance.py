"""Reject fabricated reasoner output at the ordinary evidence boundary.

MC-SPEC §2.3 defines derived as reasoner-produced and forbids asserting derived
facts. The class-specific declarations below come from the pinned alpha.2
registry/term-registry.json definitions and registry/validation-axioms.nt
provenance shapes. Carrying a caller-written DerivationRun or changing the
provenance label to Measured is not evidence that a derivation ran.

This check belongs after exact-name migration, and again after initial OWL
closure to catch source-inferred domain/range/subclass types. It must run BEFORE
the compiler produces derived outputs, never against the final result graph.
Historical stage-isolation conformance fixtures explicitly bypass admission.
"""
from rdflib import Graph, Namespace, RDF


ROOT = Namespace('https://maneuvercalculus.org/ontology/')
P = Namespace('https://maneuvercalculus.org/ontology/provenance/')

# These are output nodes, not declarations that merely carry derived fields.
# SourceStatus is deliberately absent: its registry definition explicitly
# permits asserted/measured source readings. FaceCondition, DeclaredDimension,
# Clause, ManeuverRecord and DeploymentPosture are authored source constructs.
DERIVED_NODE_SOURCES = {
    ROOT['maneuver/Core']: '2.3; 4.4.4; shape.invariant_core_provenance',
    ROOT['maneuver/core.ElementTiering']: '4.4.3.2; shape.element_tiering_provenance',
    ROOT['maneuver/Variation']: '4.4.4.1; Variation registry definition',
    ROOT['evidence/Grounding']: '7.2.1; shape.grounding_provenance',
    ROOT['detection/HealthFact']: '8.2; shape.health_fact_provenance',
    ROOT['reconstruction/Fan']: '11.1.1; ExplanationFan registry definition',
    ROOT['reconstruction/Explanation']: '11.1.1; shape.explanation_provenance',
    ROOT['reconstruction/ForcedFact']: '2.3; 11.3; shape.forced_fact_provenance',
    ROOT['reconstruction/DiagnosticObservation']: '11.2.2; DiagnosticObservation registry definition',
    ROOT['coverage/Record']: '10.3; shape.coverage_record_provenance',
    ROOT['defense/DesignProfile']: '10.5; shape.defensive_design_profile_provenance',
}


def validate_authored_provenance(graph: Graph) -> None:
    """Raise on an authored or source-inferred reasoner-only assertion.

    Expects canonical names and, at the second input gate, the locked TBox's OWL
    closure. No term is exempted merely because its IRI resembles a schema IRI.
    The locked schema defines the classes but has no instances of these output
    classes, so its own declarations do not trigger this check.
    """
    derived_claims = sorted(graph.subjects(P.kind, P['kind.derived']), key=str)
    if derived_claims:
        raise ValueError('derived provenance cannot be authored: ' + derived_claims[0].n3())
    for class_iri in sorted(DERIVED_NODE_SOURCES, key=str):
        subjects = sorted(graph.subjects(RDF.type, class_iri), key=str)
        if subjects:
            raise ValueError('derived ontology node cannot be authored: ' +
                             subjects[0].n3() + ' has type ' + class_iri.n3() +
                             ' (' + DERIVED_NODE_SOURCES[class_iri] + ')')
