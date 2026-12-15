"""Qualified per-context RDF compilation using the source's staged semantics."""
import json
from pathlib import Path
from importlib.metadata import version

from rdflib import Graph, BNode, Literal, URIRef
from rdflib.namespace import RDF, RDFS, SH, OWL
from rdflib.compare import to_canonical_graph
from owlrl import DeductiveClosure, OWLRL_Semantics
from pyshacl import validate

from . import ONTOLOGY_CORE_VERSION
from .package import SOURCES, ROOT, package, locked_profile, copy_graph, graph_digest, rows, sha

# Dependency order from final foundation conformance/run_conformance.py.
DERIVATION_ORDER = [
    'r-c3-1-satisfies', 'r-c4-1-establishes', 'r-c2-2-element-tier',
    'r-c6-1-health-ladder', 'r-c2-1-core-membership',
    'r-c2-3-denotes-same-maneuver', 'r-c2-4-canonical-maneuver',
    'r-c3-2-availability', 'r-c4-2-canunlock', 'r-c5-1-grounding-role',
    'r-c5-2-chokepoint', 'r-c7-2-occupies-cell', 'r-c7-3-coverage-gap-cell',
    'r-c8-5-empty-fan-detection', 'r-c8-1-elimination',
    'r-c8-2-forced-fact-intersection', 'r-c8-3-plausibility-rollup',
    'r-c8-4-diagnostic-counterfactual',
]
CHECK_ORDER = ['r-c7-1-profile-bounds-record', 'r-c8-6-completeness-claim-should',
               'r-fin-1-collapse-semantic-match', 'r-fin-2-projection-no-silent-drop',
               'r-fin-3-projection-order-declared', 'r-fin-4-states-separable']

LIMITS = [
    'Authored graph statements remain source assertions; structural conformance is not empirical truth.',
    'Contexts compile independently; transfers and scope claims are read against an explicitly stated core inside their source frame.',
    'Membership-comprehension expression language is unresolved in governing sources (O-1, row 37).',
    'Source rules are supplemented by versioned producers; the behavioral map separates executable evidence from source limitations and unverified branches.',
    'Alpha.2 defines coordinate structure but supplies no generalized n-ary satisfaction rule.',
    'Ordering, clock binding, threading, consumption and source withdrawal require explicit carriers; exact interval endpoints remain unresolved.',
    'Receipts retain the complete scoped premise graph, not minimal per-edge justification sets.',
]


class OntologyValidationError(ValueError):
    def __init__(self, message, report):
        super().__init__(message)
        self.report = report


def _references(value):
    """Carrier IRIs are explicit dependencies, not executable expressions."""
    if isinstance(value, dict):
        return set().union(*(_references(v) for v in value.values())) if value else set()
    if isinstance(value, list):
        return set().union(*(_references(v) for v in value)) if value else set()
    return {URIRef(value)} if isinstance(value, str) and ':' in value and not any(c.isspace() for c in value) else set()


def _withdrawn_inputs(active, removed, bindings, removed_input_ids=()):
    """Invalidate carrier conclusions whose explicit graph support was removed.

    Outgoing source structure and carrier-to-carrier references form a
    conservative dependency boundary. Identical independent RDF support survives.
    Original inputs and withdrawn source records stay in custody.
    """
    removed_only = set(removed) - set(active)
    removed_input_ids = set(removed_input_ids)
    if not removed_only and not removed_input_ids:
        return list(bindings), []
    union = set(active) | set(removed)
    affected = {}
    changed = True
    while changed:
        changed = False
        for binding in bindings:
            item = binding['input']
            if item['id'] in affected:
                continue
            seeds = _references(item)
            reached, todo = set(seeds), list(seeds)
            while todo:
                node = todo.pop()
                for subject, predicate, obj in union:
                    if subject == node and isinstance(obj, (URIRef, BNode)) and obj not in reached:
                        reached.add(obj); todo.append(obj)
            # §5.3 recomputes a core when its explicitly selected population
            # or continuation library changes. Removing a membership edge is
            # such an input change when the active enumeration is still valid.
            # Other lost source structure and empty/unknown scopes retain the
            # conservative suspension boundary.
            recomputable_scopes = set()
            if item.get('kind') == 'core_computation':
                from .analysis_requests import C, _scope
                for key in ('population_scope', 'library_scope'):
                    scope = URIRef(item[key])
                    try:
                        _scope(active, scope, Graph())
                    except ValueError:
                        continue
                    recomputable_scopes.add(scope)
            support = [triple for triple in removed_only if triple[0] in reached
                       and not (triple[0] in recomputable_scopes and triple[1] == C['scope.member'])]
            dependency = sorted(str(node) for node in seeds
                                if str(node) in affected or str(node) in removed_input_ids)
            if support or dependency:
                affected[item['id']] = {'input_id': item['id'], 'kind': 'withdrawn_input',
                    'original_kind': item['kind'], 'input': item, 'status': 'withheld',
                    'source_events': [binding['source_event']],
                    'withdrawn_support': rows(_graph(support)), 'withdrawn_input_dependencies': dependency,
                    'qualifications': [{'code': 'source-premise-withdrawn', 'source_clause': '2.3;10.4',
                        'detail': 'The computation has lost explicit source support; it is withheld pending replacement evidence.'}]}
                changed = True
    return [b for b in bindings if b['input']['id'] not in affected], [affected[k] for k in sorted(affected)]


def _graph(triples):
    graph = Graph()
    for triple in triples:
        graph.add(triple)
    return graph


def _report(graph):
    graph = to_canonical_graph(graph)
    result = []
    for node in graph.subjects(RDF.type, SH.ValidationResult):
        entry = {}
        for name, prop in [('severity', SH.resultSeverity), ('focus', SH.focusNode),
                           ('path', SH.resultPath), ('message', SH.resultMessage),
                           ('shape', SH.sourceShape), ('value', SH.value)]:
            values = sorted(n.n3() for n in graph.objects(node, prop))
            if values:
                entry[name] = values
        result.append(entry)
    return sorted(result, key=lambda r: json.dumps(r, sort_keys=True))


def _read_graph(event, pkg):
    payload = event['payload']['ontology']
    if payload.get('format') not in ('turtle', 'nt'):
        raise ValueError('ontology format must be turtle or nt')
    try:
        original = Graph().parse(data=payload['data'], format=payload['format'], publicID='urn:mc:input:')
    except Exception as exc:
        raise ValueError('invalid ontology source syntax: ' + str(exc)) from exc
    for triple in original:
        if any(isinstance(node, Literal) and node.ill_typed for node in triple):
            raise ValueError('ill-typed ontology literal; source datatype is invalid')
    graph = pkg.migrate(original)
    from .provenance import validate_authored_provenance
    validate_authored_provenance(graph)
    # The envelope supplies the compilation frame. A source cannot smuggle a
    # second declared world into that frame and have the legacy unary rule join
    # it with facts in the first. Schematic patterns need no context assertion.
    for s, p, o in graph:
        # Records carry instance statements. Schema/SHACL/rule additions belong
        # in an explicitly reviewed source lock, never an evidence envelope.
        schema_predicates = {RDFS.subClassOf, RDFS.subPropertyOf, RDFS.domain, RDFS.range}
        if p in schema_predicates or (str(p).startswith(str(OWL)) and p not in (OWL.sameAs, OWL.differentFrom)):
            raise ValueError('source schema axioms cannot change the locked ontology')
        if p == RDF.type and (o in (RDFS.Class, RDF.Property, SH.NodeShape, SH.PropertyShape)
                              or (str(o).startswith(str(OWL)) and o != OWL.NamedIndividual)):
            raise ValueError('source schema declarations require a new ontology lock')
        if p in (OWL.sameAs, OWL.differentFrom) and any(
                isinstance(n, URIRef) and str(n).startswith(ROOT) for n in (s, o)):
            raise ValueError('source identity cannot redefine a locked ontology symbol')
        if p in pkg.context_properties and str(o) != payload['context']:
            raise ValueError('embedded ontology context differs from the source frame')
        for node in (s, p, o):
            if isinstance(node, URIRef) and str(node).startswith(ROOT) and node not in pkg.known:
                raise ValueError('unknown/unregistered core ontology name: ' + str(node))
        if p in pkg.derived_only:
            raise ValueError('derived ontology verdict cannot be authored: ' + str(p))
        if isinstance(s, URIRef) and str(s).startswith(ROOT):
            raise ValueError('source records cannot redefine the locked ontology')
        if p == OWL.imports:
            raise ValueError('source graph imports are not part of the local ontology lock')
    # Canonicalize within the source, then namespace blank nodes by envelope/event.
    # Repeat labels in distinct records never become identity joins.
    result = Graph()
    prefix = sha((event['id'] + ':' + event['payload']['id']).encode())
    for triple in to_canonical_graph(graph):
        result.add(tuple(URIRef('urn:mc:blank:' + prefix + ':' + str(n)) if isinstance(n, BNode) else n
                         for n in triple))
    return result


def evaluate_graph(authored, *, source_ids=(), context=None, validate_input=True, evaluation_time=None, requests=(), inputs=()):
    """Shared stage executor; source-vector checks may retain authored derived fixtures.

    This helper is also used by compile_records through ordinary Compiler history.
    """
    pkg = package()
    data = copy_graph(pkg.core)
    for t in authored:
        data.add(t)
    DeductiveClosure(OWLRL_Semantics).expand(data)
    from .admission import validate_source_closure, validation_graph
    if validate_input:
        validate_source_closure(authored, data, pkg)
        from .provenance import validate_authored_provenance
        validate_authored_provenance(data)
    if validate_input and context is not None:
        for predicate in pkg.context_properties:
            if any(str(value) != context for value in data.objects(None, predicate)):
                raise ValueError('inferred ontology context differs from the source frame')
    from .coordinates import validate_coordinates
    if validate_input:
        validate_coordinates(validation_graph(data))
    scope_inputs = [binding for binding in inputs if binding['input']['kind'] == 'scope_enumeration']
    explicit_empty_scopes = set()
    if scope_inputs:
        from .scopes import validate_declared_scopes
        explicit_empty_scopes = validate_declared_scopes(data, scope_inputs)
        data._explicit_empty_scopes = explicit_empty_scopes
    from .temporal import qualify_state
    _, qualifications = qualify_state(data, evaluation_time, context=context) if validate_input else (data, [])
    receipts = []
    computations = []
    precondition_inputs=[binding for binding in inputs
                         if binding['input']['kind']=='precondition_completeness']
    precondition_qualifications=[]
    if precondition_inputs:
        from .scopes import precondition_completeness
        completeness=precondition_completeness(data,precondition_inputs,
            context=context,evaluation_time=evaluation_time)
        data._precondition_completeness=completeness['markers']
        computations.extend(completeness['results'])
        precondition_qualifications=completeness['qualifications']
        receipts.append({'rule':'compiler-producer:precondition-completeness',
            'source':'mc_ontology/scopes.py','source_clauses':['4.3'],
            'implementation_sha256':sha(Path(__file__).with_name('scopes.py').read_bytes()),
            'context':context,'source_events':list(source_ids),'inputs':precondition_inputs,
            'results':completeness['results']})
    if explicit_empty_scopes:
        receipts.append({'rule': 'explicit-empty-scope-enumeration', 'source_clauses': ['4.3.3'],
            'context': context, 'inputs': scope_inputs,
            'scopes': sorted(map(str, explicit_empty_scopes)),
            'detail': 'The JSON carrier explicitly enumerates zero members. It supplies the scope declaration that RDF minCount cannot express; no RDF member is fabricated.'})
    lifecycle_view = None
    lifecycle_inputs = [binding for binding in inputs if binding['input']['kind'] == 'state_lifecycle']
    if lifecycle_inputs:
        from .lifecycle import qualify
        lifecycle_view, qualifications, lifecycle_results = qualify(data, lifecycle_inputs,
                context=context, evaluation_time=evaluation_time)
        computations.extend(lifecycle_results)
        receipts.append({'rule': 'compiler-producer:state-lifecycle',
                         'source': 'mc_ontology/lifecycle.py', 'source_clauses': ['3.4', '3.4.1', '3.4.1.1', '3.4.2', '6.3'],
                         'context': context, 'source_events': list(source_ids),
                         'inputs': lifecycle_inputs, 'results': lifecycle_results,
                         'implementation_sha256': sha(Path(__file__).with_name('lifecycle.py').read_bytes())})
    qualifications.extend(precondition_qualifications)
    producer_outputs = {}
    report_graph = Graph()
    # Each receipt seals the entire scoped source graph and all preceding rule
    # outputs. This is deliberately conservative support, not a minimal proof.
    premise = sha(json.dumps({'profile': pkg.profile, 'input': graph_digest(authored)},
                            sort_keys=True).encode())
    def produce(module_name, kinds):
        nonlocal premise
        from importlib import import_module
        selected = [binding for binding in inputs if binding['input']['kind'] in kinds]
        if not selected:
            return
        module = import_module('.' + module_name, __package__)
        arguments = {'context': context, 'evaluation_time': evaluation_time}
        if module_name != 'cores':
            arguments['prior_results'] = computations
        if module_name == 'typing':
            arguments['state_qualifications'] = qualifications
        output = module.produce(data, selected, **arguments)
        from .producer_support import attach_library_provenance
        attach_library_provenance(output, computations)
        producer_outputs[module_name] = output
        for triple in output['derived']:
            data.add(triple)
        computations.extend(output['results'])
        qualifications.extend(output.get('qualifications', []))
        implementation = Path(__file__).with_name(module_name + '.py')
        receipt = {'rule': 'compiler-producer:' + module_name,
                   'source': 'mc_ontology/' + implementation.name,
                   'implementation_sha256': sha(implementation.read_bytes()),
                   'premise_chain_digest': premise, 'source_events': list(source_ids),
                   'context': context, 'inputs': selected,
                   'source_clauses': output.get('source_clauses', []),
                   'output': rows(output['derived']), 'results': output['results']}
        receipts.append(receipt)
        premise = sha((premise + json.dumps(receipt, sort_keys=True)).encode())
    for name in DERIVATION_ORDER + CHECK_ORDER:
        path = SOURCES / 'alpha2/registry/rules' / (name + '.rq')
        query = path.read_text()
        rule_input = qualify_state(data, evaluation_time, context=context)[0] if validate_input and name == 'r-c3-1-satisfies' else data
        if lifecycle_view is not None and name == 'r-c3-1-satisfies':
            rule_input = lifecycle_view
        if 'cores' in producer_outputs:
            from .cores import qualified_rule_view
            rule_input = qualified_rule_view(rule_input, name, producer_outputs['cores'])
        coverage_inputs = [binding for binding in inputs if binding['input']['kind'] == 'coverage_evaluation']
        if coverage_inputs:
            from .coverage import qualified_rule_view as coverage_rule_view
            rule_input = coverage_rule_view(rule_input, name, coverage_inputs)
        if precondition_inputs and name=='r-c3-2-availability':
            from .scopes import qualified_availability_view
            rule_input._precondition_completeness=data._precondition_completeness
            rule_input=qualified_availability_view(rule_input)
        output = rule_input.query(query).graph
        if name in CHECK_ORDER:
            for t in output:
                report_graph.add(t)
        else:
            for t in output:
                data.add(t)
        if len(output):
            receipts.append({'rule': name, 'source': str(path.relative_to(SOURCES)),
                             'rule_sha256': sha(path.read_bytes()), 'premise_chain_digest': premise,
                             'source_events': list(source_ids), 'context': context,
                             'output': rows(output)})
        premise = sha((premise + sha(path.read_bytes()) + graph_digest(output)).encode())
        if name == 'r-c4-1-establishes':
            from .establishment import reflexive_establishment
            supplement = reflexive_establishment(data)
            implementation = Path(__file__).with_name('establishment.py')
            if len(supplement):
                receipts.append({'rule': 'spec-6.1-reflexive-establishment',
                    'source': 'mc_ontology/establishment.py', 'source_clauses': ['3.3', '6.1', '6.2.1'],
                    'implementation_sha256': sha(implementation.read_bytes()),
                    'premise_chain_digest': premise, 'source_events': list(source_ids),
                    'context': context, 'output': rows(supplement)})
                for triple in supplement:
                    data.add(triple)
            premise = sha((premise + sha(implementation.read_bytes()) + graph_digest(supplement)).encode())
            produce('cores', {'perturbation_test', 'core_computation'})
        elif name == 'r-c6-1-health-ladder':
            produce('health', {'health_evaluation'})
        elif name == 'r-c5-1-grounding-role':
            produce('grounding', {'grounding_evidence'})
    produce('coverage', {'coverage_evaluation', 'design_profile'})
    produce('typing', {'typing_evaluation'})
    produce('reconstruction', {'reconstruction'})
    produce('occurrences', {'occurrence_chain'})
    DeductiveClosure(OWLRL_Semantics).expand(data)
    conforms, shacl_report, _ = validate(validation_graph(data) if validate_input else data, shacl_graph=pkg.shapes, advanced=True,
                                        inplace=False, allow_infos=True, allow_warnings=False)
    if explicit_empty_scopes:
        from .admission import instance_identity_map
        identities = instance_identity_map(data)
        canonical_empty = {identities.get(scope, scope) for scope in explicit_empty_scopes}
        waived = []
        shape = URIRef(ROOT + 'validation/shape.completeness_claim_scope')
        for result in list(shacl_report.subjects(SH.sourceShape, shape)):
            if any(focus in canonical_empty for focus in shacl_report.objects(result, SH.focusNode)):
                waived.append(result)
                shacl_report.remove((result, None, None))
                shacl_report.remove((None, SH.result, result))
        if waived:
            conforms = not any(severity in (SH.Violation, SH.Warning)
                               for severity in shacl_report.objects(None, SH.resultSeverity))
    for t in shacl_report:
        report_graph.add(t)
    violations = any(report_graph.objects(None, SH.resultSeverity)) and any(
        report_graph.triples((None, SH.resultSeverity, SH.Violation)))
    # OWL-RL records contradictions rather than throwing. They are admission
    # failures even when no separate SHACL constraint duplicates the OWL axiom.
    error_ns = 'http://www.daml.org/2002/03/agents/agent-ont#'
    owl_errors = sorted({str(message) for node in data.subjects(RDF.type, URIRef(error_ns + 'ErrorMessage'))
                         for message in data.objects(node, URIRef(error_ns + 'error'))})
    validation = {'conforms': bool(conforms and not violations and not owl_errors),
                  'results': _report(report_graph), 'owl_inconsistencies': owl_errors}
    # Report only ABox consequences and rule results, not the full reusable TBox.
    base = getattr(pkg, '_closure', None)
    if base is None:
        base = copy_graph(pkg.core)
        DeductiveClosure(OWLRL_Semantics).expand(base)
        pkg._closure = base
    derived = Graph()
    for triple in data:
        if triple not in authored and triple not in base:
            derived.add(triple)
    receipts.insert(0, {'rule': 'owl-rl-and-source-shacl', 'source_events': list(source_ids),
                        'context': context, 'input_graph_digest': graph_digest(authored),
                        'profile': pkg.profile, 'support_scope': 'complete authored context graph'})
    analyses = []
    # Invalid source graphs retain their validation report; a dependent analysis
    # must not replace that diagnosis with a missing-subject/scope exception.
    for binding in requests if validation['conforms'] else ():
        from .analysis_requests import run_analysis
        request = binding['request']
        if request['operation'] == 'defender_reachability':
            from .reachability import assess_reachability
            assessment = assess_reachability(data, request)
        elif request['operation'] == 'grounding_assessment':
            from .assessment import assess_groundings
            assessment = assess_groundings(data, request)
        else:
            assessment = run_analysis(data, request)
        request_id = sha(json.dumps(binding, sort_keys=True).encode())
        analyses.append({'request_id': request_id, 'request': request,
                         'requested_by': binding['source_event'], 'source_events': list(source_ids),
                         'profile': pkg.profile, 'evaluation_time': evaluation_time,
                         'premise_chain_digest': premise, 'source_clauses': assessment['source_clauses'],
                         'result': assessment['result'], 'derived': rows(assessment['derived'])})
    return {'context': context, 'asserted': rows(authored), 'derived': rows(derived),
            'validation': validation, 'receipts': receipts, 'qualifications': qualifications,
            'analyses': analyses, 'computations': computations}


def compile_records(events, *, evaluation_time, profile):
    expected = locked_profile()
    if profile != expected:
        raise ValueError('ontology profile does not match the locked target')
    if type(evaluation_time) is not int:
        raise ValueError('ontology evaluation time must be an explicit integer')
    pkg = package()
    contexts = {}
    ontology_events = [e for e in events if e['kind'] == 'record' and 'ontology' in e['payload']]
    withdrawals = {}
    for event in ontology_events:
        payload = event['payload']['ontology']
        if 'inputs' in payload:
            from .contracts import validate_inputs
            validate_inputs(payload['inputs'])
        for item in payload.get('inputs', {}).get('items', []):
            if item['kind'] != 'state_lifecycle':
                continue
            for withdrawal in item['withdrawals']:
                targets = [target for target in ontology_events
                           if target['payload']['source'] == withdrawal['source_id']
                           and target['payload']['ontology']['context'] == payload['context']]
                if not targets:
                    raise ValueError('withdrawal target must exist in the same source frame')
                if withdrawal['at'] <= evaluation_time:
                    for target in targets:
                        withdrawals.setdefault(target['id'], []).append({**withdrawal,
                            'withdrawn_by': event['id'], 'input_id': item['id'],
                            'source_clauses': ['2.3', '3.4', '10.4']})
    for event in events:
        if event['kind'] != 'record' or 'ontology' not in event['payload']:
            continue
        payload = event['payload']['ontology']
        context = payload.get('context')
        if not isinstance(context, str) or ':' not in context:
            raise ValueError('ontology context must be an explicit absolute IRI')
        graph, sources, requests, inputs = contexts.setdefault(context, (Graph(), [], [], []))
        if event['id'] in withdrawals:
            # Validate syntax/direct admission even for removed support. Source
            # bytes and their withdrawal attribution stay in immutable history.
            _read_graph(event, pkg)
            continue
        for t in _read_graph(event, pkg):
            graph.add(t)
        sources.append(event['id'])
        requests.extend({'source_event': event['id'], 'request': request}
                        for request in payload.get('requests', []))
        if 'inputs' in payload:
            from .contracts import validate_inputs
            validate_inputs(payload['inputs'])
            inputs.extend({'source_event': event['id'], 'source_record': event['payload']['id'],
                           'source_id': event['payload']['source'], 'input': item}
                          for item in payload['inputs']['items'])
    results = []
    for context, (graph, sources, requests, inputs) in sorted(contexts.items()):
        ids = [item['id'] for event in ontology_events if event['payload']['ontology']['context'] == context
               for item in event['payload']['ontology'].get('inputs', {}).get('items', [])]
        if len(set(ids)) != len(ids):
            raise ValueError('ontology input IDs must be unique within a frame')
        removed = Graph()
        for event in ontology_events:
            if event['id'] in withdrawals and event['payload']['ontology']['context'] == context:
                for triple in _read_graph(event, pkg):
                    removed.add(triple)
        removed_input_ids = {item['id'] for event in ontology_events if event['id'] in withdrawals
            and event['payload']['ontology']['context'] == context
            for item in event['payload']['ontology'].get('inputs', {}).get('items', [])}
        inputs, suspended = _withdrawn_inputs(graph, removed, inputs, removed_input_ids)
        request_bindings = [{'source_event': binding['source_event'],
            'input': {'kind': 'analysis_request', 'id': 'urn:mc:request:' + sha(json.dumps(binding, sort_keys=True).encode()),
                      **binding['request']}} for binding in requests]
        active_requests, suspended_requests = _withdrawn_inputs(graph, removed, request_bindings, removed_input_ids)
        active_request_ids = {binding['input']['id'] for binding in active_requests}
        requests = [binding for binding in requests
                    if 'urn:mc:request:' + sha(json.dumps(binding, sort_keys=True).encode()) in active_request_ids]
        result = evaluate_graph(graph, source_ids=sources, context=context, evaluation_time=evaluation_time,
                                requests=requests, inputs=inputs)
        result['computations'].extend(suspended)
        result['qualifications'].extend(q for row in suspended for q in row['qualifications'])
        for row in suspended_requests:
            request = {key: value for key, value in row['input'].items() if key not in ('kind', 'id')}
            result['analyses'].append({'request_id': row['input_id'], 'request': request,
                'requested_by': row['source_events'][0], 'source_events': row['source_events'],
                'profile': pkg.profile, 'evaluation_time': evaluation_time,
                'source_clauses': ['2.3', '10.4'], 'result': row, 'derived': []})
            result['qualifications'].extend(row['qualifications'])
        result['withdrawals'] = [{'source_event': event['id'],
                'source_id': event['payload']['source'], 'source_record': event['payload']['id'],
                'source_input_ids': [item['id'] for item in event['payload']['ontology'].get('inputs', {}).get('items', [])],
                'source_graph_digest': graph_digest(_read_graph(event, pkg)),
                'attribution': withdrawals[event['id']]}
            for event in ontology_events if event['id'] in withdrawals
            and event['payload']['ontology']['context'] == context]
        if result['withdrawals']:
            result['receipts'].append({'rule': 'source-scoped-withdrawal',
                                      'context': context, 'withdrawals': result['withdrawals']})
        if not result['validation']['conforms']:
            raise OntologyValidationError('ontology validation did not conform', result['validation'])
        results.append(result)
    return {'profile': expected, 'compiler': ONTOLOGY_CORE_VERSION,
            'runtime': {n: version(n) for n in ('rdflib', 'owlrl', 'pyshacl')},
            'implementation_sha256': {path.name: sha(path.read_bytes())
                                      for path in sorted(Path(__file__).parent.glob('*.py'))},
            'contexts': results, 'validation': {'conforms': True},
            'status': 'qualified-source-graph' if any(r['qualifications'] or any(a['result'].get('qualifications') for a in r['analyses']) for r in results) else 'validated-source-graph',
            'full_ontology_verified': False,
            'evaluation_time': evaluation_time, 'limits': LIMITS,
            'receipts': [{'context': r['context'], 'count': len(r['receipts'])} for r in results]}
