"""Declared synthetic fixtures. Rules contain no E/C/O status answers."""
from copy import deepcopy
from .history import History
from .engine import CORE_VERSION, GOOD


def atom(id, subject, predicate, value, *, start=0, end=None, key=1, domain='fixture-order',
         provisional=False, function=None, measured=None):
    a = {'id': id, 'subject': subject, 'predicate': predicate, 'value': value,
         'valid_time': [start, end], 'order': {'domain': domain, 'key': key},
         'provenance': 'measured' if measured else 'asserted', 'qualifiers': dict(GOOD)}
    if predicate == 'function_instance':
        a['value'] = deepcopy(value)
        a['value']['posture_evidence'] = id
    if provisional:
        a['qualifiers']['validation'] = 'provisional'
    if function:
        a['function'] = function
    if measured:
        a['test'] = measured
    return a


def record(id, source, assertions):
    return {'id': id, 'source': source, 'source_type': 'DRY_RUN_STUB', 'custody': [source, 'fixture-loader/1'],
            'raw_artifact': 'synthetic://' + id, 'parser': {'id': 'fixture-json', 'version': '1'}, 'assertions': assertions}


def function_value(attributes, *, pmq=None, capability='observe-only'):
    return {'altitude': 'occurrence', 'entity': 'fixture-entity', 'posture_evidence': 'fixture-posture/1',
            'functions': ['observe'] if capability == 'observe-only' else ['observe', 'evaluate', 'enforce'],
            'entity_types': ['fixture-entity'], 'attributes_exposed': attributes,
            'configuration_required_per_attribute': {a: {'enabled': True} for a in attributes},
            'configuration': {'enabled': True}, 'pmq_elements': pmq or [],
            'transition_capability': capability, 'runtime_state': 'up',
            'governing_policy': 'fixture-policy/1', 'reliability': 'declared-synthetic'}


def rule(id, op, **kw):
    return dict(id=id, op=op, version='1.0.1', **kw)


def context(rules, *, refs=None):
    return {'source_type': 'DRY_RUN_STUB', 'versions': {
                'contract': 'admission-clauses/0.2.0', 'spec': 'MC-SPEC/0.4.20', 'ontology': 'mc-core/0.4.20.2',
                'library': 'dry-run-library/1.0.0', 'core': CORE_VERSION,
                'mapping': 'mc-mapping-mvp/1.0.1', 'visibility': 'mc-rules-visibility/1.0.1', 'policy': 'mc-policy-mvp/1.0.1'},
            'reference_points': refs or {}, 'order_domains': ['fixture-order', 'other-source'], 'rules': rules,
            'completeness': {'scope': 'bounded S17 and macro fixture claims; not complete MC or real infrastructure',
                'extensions': ['A1-A3 source admission', 'A6 support dimensions', 'A7 outcome diagnostic frontier',
                               'A8b mandatory target qualifiers', 'N1 reference points', 'N2 sensor-control functions',
                               'N2 narrows 7.1.2 only where function-scoped observability is declared'],
                'declared_limits': ['MC-SPEC 1.5 limits travel unchanged; see spec-binding clause corpus',
                    '6.3/6.3.1 frame conditions and parallel-chain interference unspecified',
                    '0.4.20 ontology deposit stamp pending', 'No real execution provider capability or execution',
                    'No arbitrary reference-point rule engines or generalized belief model'],
                'tiebreak': None, 'clock': 'fixture logical integer time; half-open validity intervals'}}


def s17_history(path=None):
    h = History(path)
    rules = [
        rule('E1', 'query', subject='S17', predicate='repository_event', requires_function=True, presentation={'kind':'evidence'}),
        rule('E2', 'query', subject='S17', predicate='identity_binding', requires_function=True, presentation={'kind':'evidence'}),
        rule('E3', 'query', subject='S17', predicate='endpoint_mapping', requires_function=True,
             requires_value=True, requires_path='exclusive', presentation={'kind':'evidence'}),
        rule('E4', 'query', subject='release', predicate='runner_dependency', requires_function=True, presentation={'kind':'evidence'}),
        rule('C1', 'all', inputs=['E1','E2'], joins=[{'left':0,'left_field':'session','right':1,'right_field':'session'}]),
        rule('C2', 'all', inputs=['C1','E3']),
        rule('C3', 'copy', inputs=['E4']),
        rule('C4', 'query', subject='S17', predicate='adversary_control'),
        rule('O1', 'report', inputs=['C2'], annotations=['C4']),
        rule('O2', 'report', inputs=['C1'], presentation={'supported_label':'unchanged'}),
        rule('O3', 'report', inputs=['C3'], validation_cap='provisional'),
        rule('O4', 'report', inputs=['C2'], annotations=['C1','C3','C4']),
    ]
    h.append('context', context(rules, refs={'defender':'shared-default', 'developer':'shared-default'}), record_time=0)
    sources = [
        ('repository', 'repo-audit', atom('a-repo', 'S17', 'repository_event', {'session':'S17','action':'profile-change'}, function='repo-audit')),
        ('identity', 'identity-map', atom('a-identity', 'S17', 'identity_binding', {'session':'S17','account':'A'}, function='identity-map')),
        ('mapping', 'endpoint-map', atom('a-mapping-v1', 'S17', 'endpoint_mapping', {'session':'S17','endpoint':'Laptop L','exclusive':True}, provisional=True, function='endpoint-map')),
        ('workflow', 'workflow-inventory', atom('a-workflow', 'release', 'runner_dependency', {'release':'release','runner':'R'}, end=200, function='workflow-inventory')),
    ]
    config = []
    for name, fun, a in sources:
        config.append(atom('f-' + name, fun, 'function_instance', function_value([a['predicate']])))
        for ref in ('defender', 'developer'):
            granted = ref == 'defender' or name in ('repository', 'identity')
            config.append(atom('access-' + ref + '-' + name, ref, 'canAccess:' + fun, granted))
            config.append(atom('observed-' + ref + '-' + name, ref, 'observedBy:record-' + name, granted))
    h.append('record', record('posture-s17', 'fixture-author', config), record_time=1)
    for index, (name, source, a) in enumerate(sources, 2):
        h.append('record', record('record-' + name, source, [a]), record_time=index)
    return h


def correct_s17(h):
    correction = atom('a-mapping-v2', 'S17', 'endpoint_mapping',
                      {'session':'S17','endpoint':'Shared relay','exclusive':False}, key=2, function='endpoint-map')
    h.append('record', record('record-mapping-correction', 'endpoint-map', [correction]), record_time=10)
    h.append('record', record('correction-testimony', 'fixture-author', [
        atom('observed-correction', 'defender', 'observedBy:record-mapping-correction', True)]), record_time=10)
    return h


def remove_s17_attribute(h):
    h.append('record', record('posture-s17-missing-attribute', 'fixture-author', [
        atom('f-repo-missing-attribute', 'repo-audit', 'function_instance', function_value([]), key=2)]), record_time=20)
    return h


def test_receipt(id, observed):
    return {'id': id, 'date': 100, 'varied': 'declared synthetic scenario input', 'observed': observed,
            'criterion': 'fixture result field', 'population': ['one synthetic macro case'], 'source_type': 'DRY_RUN_STUB'}


def macro_history(*, mode='signed-internal', signed=True, internal=True, observed='Allow',
                  runtime='up', capability='can-prevent', path=None):
    h = History(path)
    rules = [rule('mode', 'query', subject='macro-policy', predicate='mode', requires_function=True),
             rule('signed', 'query', subject='macro-input', predicate='signed'),
             rule('internal', 'query', subject='macro-input', predicate='internal')]
    for name, value_path in [('runtime','runtime_state'), ('capability','transition_capability'), ('altitude','altitude'),
                             ('P-coverage','pmq_elements.P'), ('m-coverage','pmq_elements.m'), ('Q-coverage','pmq_elements.Q')]:
        rules.append(rule(name, 'query', subject='macro-function', predicate='function_instance', value_path=value_path))
    rules += [rule('expected', 'policy', inputs=['mode','signed','internal','runtime','capability','altitude'],
                   fields=['mode','signed','internal','runtime','capability','altitude'],
                   requires={'runtime':'up','capability':'can-prevent','altitude':'occurrence'},
                   branches=[{'when':{'mode':'block-all'},'then':'Block'},
                             {'when':{'mode':'signed-internal','signed':True,'internal':True},'then':'Allow'},
                             {'when':{'mode':'signed-internal'},'then':'Block'}], package='mc-policy-mvp/1.0.1'),
              rule('observed', 'query', subject='macro-run', predicate='outcome'),
              rule('execution', 'query', subject='macro-run', predicate='execution'),
              rule('visibility', 'query', subject='macro-run', predicate='telemetry'),
              rule('detection', 'query', subject='macro-run', predicate='detector'),
              rule('comparison', 'compare', inputs=['expected','observed']),
              rule('discriminating-observations', 'diagnostic', inputs=['comparison'],
                   questions=['independent posture capture', 'policy evaluation trace',
                              'execution fidelity receipt', 'independent outcome observation'])]
    h.append('context', context(rules), record_time=0)
    fv = function_value(['mode','outcome'], pmq={'P':'signing-state', 'm':'macro-evaluation', 'Q':'process-start'}, capability=capability)
    fv['runtime_state'] = runtime
    h.append('record', record('macro-posture', 'synthetic-posture', [
        atom('macro-mode','macro-policy','mode',mode,function='macro-function'), atom('macro-signed','macro-input','signed',signed),
        atom('macro-internal','macro-input','internal',internal), atom('macro-function-instance','macro-function','function_instance',fv)]), record_time=1)
    if observed is not None:
        h.append('record', record('macro-run-record', 'synthetic-scenario-run', [
            atom('macro-observed','macro-run','outcome',observed, measured=test_receipt('test-outcome',observed)),
            atom('macro-execution','macro-run','execution','completed', measured=test_receipt('test-execution','completed')),
            atom('macro-telemetry','macro-run','telemetry','present', measured=test_receipt('test-telemetry','present')),
            atom('macro-detector','macro-run','detector','not-reported', measured=test_receipt('test-detector','not-reported'))]), record_time=2)
    return h
