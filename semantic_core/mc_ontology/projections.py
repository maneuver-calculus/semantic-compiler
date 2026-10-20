"""Pure, scope-explicit reference lenses, MC-SPEC §§12.1–12.2.

These functions copy/group compiled ontology output. They never invoke a
reasoner, recompute coverage, assume a default coverage projection, alter a
snapshot, or merge distinct context frames/times/postures.
"""
import copy
import hashlib
import json

from .producer_support import fields, iri, iris, qualification, timestamp

M = 'https://maneuvercalculus.org/ontology/maneuver/'
W = 'https://maneuvercalculus.org/ontology/world/'
D = 'https://maneuvercalculus.org/ontology/detection/'
F = 'https://maneuvercalculus.org/ontology/defense/'


def _verdict(record):
    verdict = record.get('verdict')
    if not isinstance(verdict, dict) or not verdict.get('projection'):
        return None
    return True if verdict.get('value') == 'covered' else False if verdict.get('value') == 'not-covered' else None


def _unanimous(records):
    values = [_verdict(r) for r in records]
    return False if False in values else True if values and all(v is True for v in values) else None


def _uri(term):
    return term[1:-1] if isinstance(term, str) and term.startswith('<') and term.endswith('>') else None


def project_ontology(ontology, request, snapshot_id):
    """Return a detached projection and complete evidence for one named frame.

    Common request: lens, context; optional maneuvers and at_time. Tool accepts
    tool; environment accepts posture; composite requires sequence (repeats are
    legal). Composite ordering selects a structural presentation, not a claim
    that a partial canUnlock edge is an executed chronology or full availability.
    Incident uses the caller-supplied immutable snapshot identity, not a clock.
    """
    if not isinstance(request, dict) or request.get('lens') not in ('tool','composite','incident','environment'):
        raise ValueError('lens must be tool, composite, incident, or environment')
    lens = request['lens']
    optional = {'maneuvers','at_time'} | ({'tool'} if lens == 'tool' else {'posture'} if lens == 'environment' else set())
    required = {'lens','context'} | ({'sequence'} if lens == 'composite' else set())
    fields(request, required, optional)
    iri(request['context'],'context')
    if 'maneuvers' in request:
        iris(request['maneuvers'],'maneuvers')
    if 'at_time' in request:
        timestamp(request['at_time'])
    for key in ('tool','posture'):
        if key in request:
            iri(request[key],key)
    if lens == 'composite':
        if not isinstance(request['sequence'],list) or not request['sequence']:
            raise ValueError('composite needs an explicit nonempty structural sequence')
        for maneuver in request['sequence']:
            iri(maneuver,'sequence maneuver')
    if not isinstance(snapshot_id,str) or not snapshot_id:
        raise ValueError('an exact snapshot identity is required')
    frames = [c for c in ontology.get('contexts',[]) if c['context'] == request['context']]
    if len(frames) != 1:
        raise ValueError('projection requires one existing context frame')
    frame = frames[0]
    candidates = [r for r in frame.get('computations',[]) if r.get('kind') == 'coverage_evaluation']
    tools = {}
    for triple in frame.get('asserted',[]) + frame.get('derived',[]):
        s,p,o = map(_uri,triple)
        if p == M+'record.realized_by_tool' and s and o:
            tools.setdefault(s,set()).add(o)
        elif p == W+'tool.realizes_maneuver' and s and o:
            tools.setdefault(o,set()).add(s)
    selected, omitted = [], []
    for record in candidates:
        keep = ('maneuvers' not in request or record['maneuver'] in request['maneuvers'])
        keep = keep and ('at_time' not in request or timestamp(record['at_time']) == timestamp(request['at_time']))
        keep = keep and ('posture' not in request or record['posture'] == request['posture'])
        keep = keep and ('tool' not in request or request['tool'] in tools.get(record['maneuver'],set()))
        keep = keep and (lens != 'composite' or record['maneuver'] in request['sequence'])
        (selected if keep else omitted).append(record)
    # All original selected records are copied intact; the evidence block also
    # retains omitted readouts and every asserted/derived triple within the frame.
    selected = sorted(copy.deepcopy(selected),key=lambda r:(r.get('at_time',''),r.get('posture',''),r['maneuver'],r.get('input_id','')))
    result = {'schema_version':'mc-ontology-projection/1','lens':lens,'snapshot_id':snapshot_id,
        'profile':copy.deepcopy(ontology.get('profile')),'request':copy.deepcopy(request),
        'context':request['context'],'coverage':selected,
        'selection':{'context':request['context'],
            'excluded_contexts':[c['context'] for c in ontology.get('contexts',[]) if c is not frame],
            'excluded_coverage_inputs':[r.get('input_id') for r in omitted],
            'narrowing':copy.deepcopy({k:v for k,v in request.items() if k != 'lens'}),
            'source_evidence_retained':'entire selected context, including omitted readouts'},
        'ordering':{'kind':'lexical-display','keys':['at_time','posture','maneuver','input_id'],
            'claims_chronology':False,'source_computation_order_preserved_in_evidence':True},
        'evidence':copy.deepcopy(frame),'limits':copy.deepcopy(ontology.get('limits',[])),
        'qualifications':copy.deepcopy(frame.get('qualifications',[])),
        'source_clauses':['12.1','12.2'],
        'source_snapshot_digest':hashlib.sha256(json.dumps(ontology,sort_keys=True,separators=(',',':')).encode()).hexdigest()}
    if lens == 'tool':
        groups = {}
        known_tools = ({request['tool']} if 'tool' in request else
            {tool for memberships in tools.values() for tool in memberships})
        if 'tool' not in request and any(not tools.get(r['maneuver']) for r in selected):
            known_tools.add(None)
        for tool in sorted(known_tools,key=lambda value:value or ''):
            known_population = {maneuver for maneuver,memberships in tools.items() if tool in memberships}
            if tool is None:
                known_population = {r['maneuver'] for r in selected if not tools.get(r['maneuver'])}
            population = known_population.intersection(request['maneuvers']) if 'maneuvers' in request else known_population
            available = [r for r in candidates if r['maneuver'] in population]
            coordinates = {(r['posture'],request.get('at_time',r['at_time'])) for r in available}
            if not coordinates:
                coordinates = {(None,request.get('at_time'))}
            for posture,at_time in sorted(coordinates,key=lambda pair:tuple(v or '' for v in pair)):
                readings = [copy.deepcopy(r) for r in selected if r['maneuver'] in population
                    and r['posture']==posture and at_time is not None
                    and timestamp(r['at_time'])==timestamp(at_time)]
                represented = {r['maneuver'] for r in readings}
                groups[(tool,posture,at_time)] = {'tool':tool,'posture':posture,'at_time':at_time,
                    'coverage':readings,'known_maneuvers':sorted(known_population),
                    'selected_maneuvers':sorted(population),'missing_coverage':sorted(population-represented),
                    'population_basis':'known tool realization relations in the selected context',
                    'explicit_subset':'maneuvers' in request}
        for group in groups.values():
            intact = _unanimous(group['coverage'])
            # A known negative already witnesses a gap. Missing readouts only
            # prevent a universal positive over the declared known population.
            if group['missing_coverage'] and intact is not False:
                intact = None
            group['gap'] = None if intact is None else not intact
            if group['missing_coverage']:
                group['qualifications'] = [qualification('tool-coverage-unreported','10.4;12.1;12.2',
                    'Known selected tool maneuvers have no coverage readout at this posture/time.',
                    maneuvers=copy.deepcopy(group['missing_coverage']))]
            group['named_projections'] = sorted({r['verdict']['projection'] for r in group['coverage'] if isinstance(r.get('verdict'),dict) and r['verdict'].get('projection')})
            if len(group['named_projections']) > 1:
                group['gap'] = None
                group['qualification'] = 'Different declared projections are not combined into one comparable tool verdict.'
        result['groups'] = list(groups.values())
    elif lens == 'composite':
        chain = []
        for position,maneuver in enumerate(request['sequence']):
            readings = [copy.deepcopy(r) for r in selected if r['maneuver'] == maneuver]
            chain.append({'position':position,'maneuver':maneuver,'coverage':readings,
                          'covered':_verdict(readings[0]) if len(readings) == 1 else None})
        contexts = {(r['posture'],r['at_time']) for r in selected}
        projections = {r['verdict']['projection'] for r in selected if isinstance(r.get('verdict'),dict) and r['verdict'].get('projection')}
        values = [link['covered'] for link in chain]
        comparable = len(contexts) == 1 and len(projections) <= 1
        result['chain'] = chain
        result['intact'] = (False if False in values else True if all(v is True for v in values) else None) if comparable else None
        result['ordering'] = {'kind':'request-declared-structural-sequence','sequence':copy.deepcopy(request['sequence']),
            'claims_chronology':False,'source_computation_order_preserved_in_evidence':True,
            'meaning':'A selected coverage readout order, not inferred availability, causal enablement or an occurrence timeline.'}
        if result['intact'] is None:
            result['qualifications'].append(qualification('composite-readout-undetermined','12.2',
                'Every link requires one existing named coverage verdict at the same posture/time and under the same projection.'))
    elif lens == 'incident':
        result['capture'] = {'snapshot_id':snapshot_id,'frozen':True,
            'meaning':'Exact compiled snapshot supplied by the caller; no live refresh or latest-state substitution.'}
    else:
        configurations, designs, unresolved = {}, [], []
        represented_health=set()
        for record in selected:
            for face in record.get('faces',[]):
                represented_health.add((face['face'],record['at_time']))
                key = (face['face'],record['posture'],record['at_time'])
                row = {'face':face['face'],'posture':record['posture'],'at_time':record['at_time'],
                    'health':face.get('health'),'coverage_input':record.get('input_id'),
                    'qualifications':copy.deepcopy(face.get('qualifications',[]))}
                if face.get('health') is None:
                    unresolved.append(row)
                elif face['health'] != 'live':
                    configurations[key] = row
            for cell in record.get('profile',{}).get('cells',[]):
                if cell.get('available') is False:
                    designs.append({'maneuver':record['maneuver'],'cell':cell['cell'],
                        'profile':record['profile'].get('id'),'finding':'no-breaking-placement',
                        'meaning':'The profile excludes a structural break at this cell; this does not mean a detect cell cannot observe.',
                        'qualifications':copy.deepcopy(record['profile'].get('qualifications',[]))})
                elif cell.get('available') is True:
                    unreachable = [c for c in cell.get('candidates',[]) if c.get('reachable') is False]
                    if unreachable:
                        designs.append({'maneuver':record['maneuver'],'cell':cell['cell'],
                            'profile':record['profile'].get('id'),'finding':'unreachable-defeating-values',
                            'meaning':'These structural candidates have no reachable defeating value under the declared range; unknown candidate reach is not a negative result.',
                            'candidates':copy.deepcopy(unreachable),
                            'qualifications':copy.deepcopy(record['profile'].get('qualifications',[]))})
        # §12.2 says every catalog face, not only faces for which a coverage
        # record could be completed. Read already-produced health directly too.
        triples=[tuple(map(_uri,t)) for t in frame.get('asserted',[])+frame.get('derived',[])]
        deployed_actions={o for s,p,o in triples if p==F+'posture.deploys' and s==request.get('posture')}
        deployed_faces={o for s,p,o in triples if p==F+'maneuver.observes_face' and s in deployed_actions}
        for computation in frame.get('computations',[]):
            if computation.get('kind')!='health_evaluation':
                continue
            at_time=computation['at_time']
            if 'at_time' in request and timestamp(at_time)!=timestamp(request['at_time']):
                continue
            for face in computation['faces']:
                if (face['face'],at_time) in represented_health:
                    continue
                if 'posture' in request and face['face'] not in deployed_faces:
                    continue
                if 'maneuvers' in request and not any(s==face['face'] and p==D+'face.watches_maneuver'
                                                      and o in request['maneuvers'] for s,p,o in triples):
                    continue
                row={'face':face['face'],'posture':request.get('posture'),'at_time':at_time,
                     'health':face.get('health'),'health_input':computation.get('input_id'),
                     'qualifications':copy.deepcopy(face.get('qualifications',[]))}
                if face.get('health') is None:
                    unresolved.append(row)
                elif face['health']!='live':
                    configurations[(face['face'],request.get('posture'),at_time)]=row
        result['configuration_gaps'] = list(configurations.values())
        result['design_gaps'] = designs
        result['undetermined_health'] = unresolved
    return result
