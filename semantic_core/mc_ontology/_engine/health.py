"""Time-indexed health production from ordinary observations, MC-SPEC §§8.1–8.9.

The complete §8.2 table lives in the source HTML, not the clause-only extract.
No source is assumed up. Availability, channel trust and causal attribution are
separate. This producer implements validation override missing in the inherited
health rule, so it runs after that rule and before coverage consumers.
"""
import copy
import json
from datetime import date,datetime

from rdflib import Graph, Namespace, RDF, URIRef

from .producer_support import (C, derivation, envelope, evaluation, fact, fields,
    identifier, iri, iris, qualification, timestamp)

D = Namespace('https://maneuvercalculus.org/ontology/detection/')


def validate_input(item):
    fields(item, {'kind', 'id', 'faces', 'at_time', 'source_statuses'},
           {'resource_statuses', 'control_effects', 'killed_controls', 'face_dependencies',
            'shared_dependency_scope', 'condition_observations'})
    if item['kind'] != 'health_evaluation':
        raise ValueError('wrong health carrier kind')
    iri(item['id']); iris(item['faces'], 'faces', True); timestamp(item['at_time'])
    if not isinstance(item['source_statuses'], list):
        raise ValueError('source_statuses must be a list')
    for row in item['source_statuses']:
        fields(row, {'source', 'availability', 'trust'}, {'attribution', 'evidence'})
        iri(row['source'])
        if row['availability'] not in ('up', 'down', 'unreported') or row['trust'] not in ('trusted', 'untrusted', 'unknown'):
            raise ValueError('invalid source availability or independent trust')
        _attribution(row)
        if 'evidence' in row:
            iris(row['evidence'], 'evidence')
    for row in item.get('resource_statuses', []):
        fields(row, {'resource', 'availability'}, {'attribution'})
        iri(row['resource']); _attribution(row)
        if row['availability'] not in ('up', 'down', 'unreported'):
            raise ValueError('invalid resource availability')
    for row in item.get('control_effects', []):
        fields(row, {'control', 'source'}, {'attribution'})
        iri(row['control']); iri(row['source']); _attribution(row)
    iris(item.get('killed_controls', []), 'killed_controls')
    for row in item.get('face_dependencies', []):
        fields(row, {'face', 'requires_faces'})
        iri(row['face']); iris(row['requires_faces'], 'requires_faces')
    if 'shared_dependency_scope' in item and not isinstance(item['shared_dependency_scope'], str):
        raise ValueError('shared_dependency_scope must describe checked and unchecked dependencies')
    for row in item.get('condition_observations', []):
        fields(row, {'condition', 'satisfied'}, {'fired_at'})
        iri(row['condition'])
        if not isinstance(row['satisfied'], bool):
            raise ValueError('condition satisfaction must be boolean')
        if 'fired_at' in row:
            timestamp(row['fired_at'])


def _attribution(row):
    if 'attribution' in row:
        fields(row['attribution'], {'kind'}, {'actor'})
        if row['attribution']['kind'] not in ('adversary', 'defensive-change', 'unattributed'):
            raise ValueError('invalid source attribution')
        if 'actor' in row['attribution']:
            iri(row['attribution']['actor'])


def _cycle_check(dependencies):
    visiting, visited = set(), set()
    def visit(node):
        if node in visiting:
            raise ValueError('face dependency cycle is a modeling defect (8.4)')
        if node in visited:
            return
        visiting.add(node)
        for child in dependencies.get(node, ()):
            visit(child)
        visiting.remove(node); visited.add(node)
    for node in dependencies:
        visit(node)


def _source(graph, item, source, identify=lambda node:node):
    rows = [copy.deepcopy(s) for s in item['source_statuses'] if identify(iri(s['source'])) == source]
    authored=bool(rows)
    # RDF readings are eligible only at exactly the requested time. No arrival
    # order, latest-value carry-forward or native-integer/dateTime mapping.
    if not rows:
        for reading in graph.subjects(D['source_status.source'], source):
            contexts = graph.objects(reading, C.at_evaluation_context)
            if any(any(timestamp(str(t)) == timestamp(item['at_time'])
                       for t in graph.objects(ec, C['evaluation.time'])) for ec in contexts):
                for av in graph.objects(reading, D['source_status.availability']):
                    value = str(av).removeprefix(str(D['source.availability.']))
                    trusts = list(graph.objects(source, D['source.trust']))
                    trust = str(trusts[0]).removeprefix(str(D['source.trust.'])) if len(trusts) == 1 else 'unknown'
                    rows.append({'source': str(source), 'availability': value, 'trust': trust})
    availability={r['availability'] for r in rows}
    trusts={r['trust'] for r in rows}
    value=copy.deepcopy(rows[0]) if rows else {}
    value.update(source=str(source),observations=rows,
        availability=next(iter(availability)) if len(availability)==1 else 'unreported',
        trust=next(iter(trusts)) if len(trusts)==1 else 'unknown')
    if len(availability)!=1:
        value['reason']='conflicting-source-readings' if rows else 'unreported-source'
    elif len(trusts)!=1:
        value['reason']='conflicting-trust-readings'
    # The rows are retained verbatim as premises. The RDF SourceStatus below
    # is the effective result after resource/control dependencies, not a
    # relabeling of those authored observations as derived evidence.
    value['observation_provenance']='asserted-carrier' if authored else 'source-rdf'
    value['availability_provenance']='derived-effective-availability'
    resource_evidence = []
    for resource in sorted({identify(n) for n in graph.objects(source, D['source.shares_collection_via'])}, key=str):
        readings = [r for r in item.get('resource_statuses', []) if identify(iri(r['resource'])) == resource]
        states = {r['availability'] for r in readings}
        resource_evidence.append({'resource': str(resource), 'readings': copy.deepcopy(readings)})
        if states == {'down'}:
            value['availability'] = 'down'
        elif states != {'up'} and value['availability'] != 'down':
            value['availability'] = 'unreported'
    for effect in item.get('control_effects', []):
        if (identify(iri(effect['source'])) == source and identify(iri(effect['control'])) in
                {identify(iri(n)) for n in item.get('killed_controls', [])}):
            value['availability'] = 'down'
            value.setdefault('control_effects', []).append(copy.deepcopy(effect))
    if resource_evidence:
        value['shared_resources'] = resource_evidence
    return value


def produce(graph, bindings, *, context, evaluation_time, prior_results=()):
    from .admission import instance_identity_map
    identities=instance_identity_map(graph)
    identify=lambda node:identities.get(node,node)
    derived, results, all_qualifications = Graph(), [], []
    for binding in bindings:
        item = binding['input']; validate_input(item)
        dependencies = {r['face']: r['requires_faces'] for r in item.get('face_dependencies', [])}
        _cycle_check(dependencies)
        run = derivation(derived, item, context, evaluation_time)
        ec = evaluation(derived, item['at_time'])
        face_results = {}
        def evaluate(face_name):
            if face_name in face_results:
                return face_results[face_name]
            face = iri(face_name)
            if (face, RDF.type, D.Face) not in graph:
                raise ValueError('health faces must be typed DetectionFaces')
            trigger = sorted({identify(n) for n in graph.objects(face, D['face.trigger_source'])}, key=str)
            enrichment = sorted({identify(n) for n in graph.objects(face, D['face.enrichment_source'])}, key=str)
            sources = {source: _source(graph, item, source,identify) for source in set(trigger + enrichment)}
            q = []
            if not trigger:
                q.append(qualification('missing-trigger-declaration', '8.1', 'A face needs an explicit nonempty trigger set.'))
            unknown = [str(s) for s, status in sources.items() if status['availability'] == 'unreported']
            if unknown:
                q.append(qualification('unreported-health-dependency', '8.2.1',
                    'Unreported or conflicting readings remain gaps; only already-forced table outcomes may be decided.', sources=sorted(unknown)))
            combinators = list(graph.objects(face, D['face.combinator']))
            comb = str(combinators[0]).removeprefix(str(D['combinator.'])) if len(combinators) == 1 else None
            thresholds = list(graph.objects(face, D['face.combinator_threshold']))
            threshold = len(trigger) if comb == 'required' else 1 if comb == 'redundant' else None
            if thresholds:
                if len(thresholds) != 1 or not isinstance(thresholds[0].toPython(), int) or isinstance(thresholds[0].toPython(), bool):
                    threshold = None
                else:
                    declared = int(thresholds[0])
                    if threshold is not None and declared != threshold:
                        threshold = None
                    else:
                        threshold = declared
            valid_threshold=(comb in ('required', 'redundant', 'k_of_n', 'trigger_plus_enrichment')
                             and threshold is not None and 1 <= threshold <= len(trigger))
            if not valid_threshold:
                q.append(qualification('undeclared-or-invalid-threshold', '8.4.1', 'No permissive combinator or threshold is inferred.'))
            upstream = [evaluate(dep) for dep in dependencies.get(face_name, [])]
            if any(r['health'] is None for r in upstream):
                q.append(qualification('unknown-face-dependency', '8.4', 'A required upstream face has unresolved health.'))
            known = not q
            n_up = sum(sources[s]['availability'] == 'up' for s in trigger)
            max_up=n_up+sum(sources[s]['availability']=='unreported' for s in trigger)
            telemetry = None
            if valid_threshold and (max_up<threshold or any(r['health']=='blind' for r in upstream)):
                telemetry='blind'
            elif known:
                if n_up < threshold or any(r['health'] == 'blind' for r in upstream):
                    telemetry = 'blind'
                elif any(sources[s]['availability'] == 'down' for s in enrichment):
                    telemetry = 'degraded'
                elif n_up == threshold:
                    telemetry = 'uncertain'
                else:
                    telemetry = 'live'
            for source in trigger:
                status = sources[source]
                if status['availability'] == 'up' and status['trust'] != 'trusted':
                    q.append(qualification('untrusted-trigger-used' if status['trust'] == 'untrusted' else 'trigger-trust-unreported',
                        '8.2.2', 'Trigger availability does not establish channel trust.', source=str(source)))
            if comb in ('redundant', 'k_of_n', 'trigger_plus_enrichment') and 'shared_dependency_scope' not in item:
                q.append(qualification('shared-dependency-scope-unstated', '8.4.2',
                    'Redundancy is conditional on unenumerated shared dependencies; no independence assumption is added.'))
            validations = set(graph.objects(face, D['face.validation_status']))
            failed = D['validation.status.failed'] in validations
            health = 'blind' if failed else telemetry
            dates=list(graph.objects(face,D['face.validation_date']))
            tests=list(graph.objects(face,D['face.validation_test']))
            tested_date=dates[0].toPython() if len(dates)==1 else None
            validation_current=(validations=={D['validation.status.validated']} and len(tests)==1
                and bool(str(tests[0]).strip()) and isinstance(tested_date,date)
                and not isinstance(tested_date,datetime) and tested_date<=timestamp(item['at_time']).date())
            if D['validation.status.validated'] in validations and not validation_current:
                q.append(qualification('validation-not-established-at-time','8.5;8.2.4;11.3',
                    'Absence elimination requires a dated validation test established at or before this observation time.'))
            conditions = sorted({identify(c) for c in graph.objects(face, D['face.requires_condition'])}, key=str)
            condition_results = []
            for condition in conditions:
                observations = sorted((copy.deepcopy(r) for r in item.get('condition_observations', [])
                    if identify(iri(r['condition'])) == condition), key=lambda r: json.dumps(r, sort_keys=True))
                deadlines = {d for name in set(identities) | {condition} if identify(name) == condition
                             for d in graph.objects(name, D['condition.fires_within'])}
                outcomes=[]
                for observation in observations:
                    outcome=observation['satisfied']
                    if 'fired_at' in observation and timestamp(observation['fired_at']) > timestamp(item['at_time']):
                        q.append(qualification('condition-observation-in-future', '8.2.4;8.5',
                            'A firing after the requested health time cannot establish the condition at that time.',
                            condition=str(condition), observation=copy.deepcopy(observation)))
                        # Retain this premise in custody, but it is not an
                        # observation at the requested time. It cannot either
                        # establish or weaken other eligible current evidence.
                        # Future-only evidence leaves outcomes empty/unknown.
                        continue
                    elif deadlines:
                        if len(deadlines)!=1 or 'fired_at' not in observation:
                            outcome=None
                            q.append(qualification('condition-timing-unestablished', '8.5',
                                'A timed condition requires a firing time and one declared deadline.', condition=str(condition)))
                        elif timestamp(observation['fired_at']) > timestamp(str(next(iter(deadlines)))):
                            outcome=False
                    outcomes.append(outcome)
                conflict=True in outcomes and False in outcomes
                if conflict:
                    q.append(qualification('condition-observation-conflict', '8.2.4;8.5',
                        'Contradictory condition observations have no declared arbitration order; all premises are retained.',
                        condition=str(condition)))
                satisfied=outcomes[0] if outcomes and not conflict and None not in outcomes else None
                if not observations:
                    q.append(qualification('condition-observation-unreported', '8.5',
                        'No condition observation establishes satisfaction at this health time.', condition=str(condition)))
                condition_results.append({'condition': str(condition), 'satisfied': satisfied,
                    'observation':copy.deepcopy(observations[0]) if len(observations)==1 else None,
                    'observations':observations, 'conflict':conflict})
            if any(c['satisfied'] is False for c in condition_results):
                health = 'blind'
            elif health != 'blind' and any(c['conflict'] for c in condition_results):
                health = None
            absence_ok = (health not in (None, 'blind') and validation_current
                          and all(sources[s]['trust'] == 'trusted' for s in trigger)
                          and all(c['satisfied'] is True for c in condition_results))
            hf = identifier('health', item['id'], context, evaluation_time, face_name)
            # A HealthFact with no value preserves the derivation gap. Its source
            # provenance and evaluation time remain inspectable.
            fact(derived, hf, D.HealthFact, run)
            derived.add((hf, D['health_fact.face'], face)); derived.add((hf, C.at_evaluation_context, ec))
            if health is not None:
                derived.add((hf, D['health_fact.value'], D['health.' + health]))
            for source, status in sources.items():
                ss = identifier('source-status', item['id'], context, evaluation_time, str(source))
                fact(derived, ss, D.SourceStatus, run)
                derived.add((ss, D['source_status.source'], source)); derived.add((ss, C.at_evaluation_context, ec))
                derived.add((ss, D['source_status.availability'], D['source.availability.' + status['availability']]))
            result = {'face': face_name, 'health_fact': str(hf), 'health': health,
                'telemetry_health': telemetry, 'trigger_count': len(trigger), 'up_trigger_count': n_up,
                'threshold': threshold, 'maximum_possible_up_trigger_count':max_up,
                'sources': [sources[s] for s in sorted(sources, key=str)],
                'condition_results': condition_results, 'dependency_faces': [r['face'] for r in upstream],
                'validation_failed_override': failed,'validation_established_at_time':validation_current,
                'absence_evidence_eligible': absence_ok,
                'qualifications': q, 'escalation_required': health is None}
            face_results[face_name] = result
            return result
        for name in item['faces']:
            evaluate(name)
        face_list = [face_results[name] for name in sorted(face_results)]
        qs = [q for result in face_list for q in result['qualifications']]
        all_qualifications.extend(qs)
        results.append(envelope(binding, context, evaluation_time, at_time=item['at_time'],
            faces=face_list, qualifications=qs, source_clauses=['8.1', '8.2', '8.2.1', '8.2.2', '8.2.3', '8.2.4', '8.3', '8.4', '8.4.1', '8.4.2', '8.5', '8.8']))
    return {'derived': derived, 'results': results, 'qualifications': all_qualifications}
