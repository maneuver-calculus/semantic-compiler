"""Closed, versioned compiler inputs for defined MC computations.

These carriers belong to the integration API, not the upstream RDF vocabulary.
Each original carrier stays in its immutable source record and derivation receipt.
"""
from importlib import import_module

VERSION = 'mc-ontology-inputs/1'
MODULES = {
    'perturbation_test': 'required_sets', 'core_computation': 'cores',
    'grounding_evidence': 'grounding', 'health_evaluation': 'health',
    'coverage_evaluation': 'coverage', 'design_profile': 'coverage',
    'state_lifecycle': 'lifecycle', 'reconstruction': 'reconstruction',
    'typing_evaluation': 'typing',
    'scope_enumeration': 'scopes',
    'precondition_completeness': 'scopes',
    'occurrence_chain': 'occurrences',
}


def validate_inputs(value):
    if (not isinstance(value, dict) or set(value) != {'schema_version', 'items'}
            or value['schema_version'] != VERSION or not isinstance(value['items'], list)):
        raise ValueError('ontology inputs require mc-ontology-inputs/1 and an items list')
    identifiers = set()
    for item in value['items']:
        if not isinstance(item, dict) or item.get('kind') not in MODULES:
            raise ValueError('unknown ontology input kind')
        import_module('.' + MODULES[item['kind']], __package__).validate_input(item)
        if item['id'] in identifiers:
            raise ValueError('duplicate ontology input ID')
        identifiers.add(item['id'])
    return value
