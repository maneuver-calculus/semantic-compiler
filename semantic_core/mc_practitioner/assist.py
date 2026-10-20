"""Trial-model proposals enter accepted MC as provisional interpretation inputs."""
from pathlib import Path
from time import perf_counter
from mc_mvp import Compiler, History
from mc_adapter.adapter import CORE_REVISION, semantic_body
from mc_adapter.release import canonical, digest, loads, require, sha
from . import VERSION
from .packet import write_new
from .runtime import verify_runtime


def compile_assistance(packet, proposal, *, evaluation_time=0):
    started = perf_counter()
    runtime_verification = verify_runtime()
    require(proposal['schema_version'] == 'mc-practitioner.proposal.v1', 'unsupported proposal format')
    producer = proposal['producer']
    require(producer['model'] == packet['runtime_config']['model']
            and producer['effort'] == packet['runtime_config']['effort'], 'proposal/runtime configuration differs')
    require(all(isinstance(producer.get(key), str) and producer[key] for key in ('model', 'model_version', 'effort', 'prompt')), 'actual producer metadata required')
    extractions, queries, assessments = (proposal[key] for key in ('extractions', 'queries', 'assessments'))
    require(0 < len(extractions) <= 256 and 0 < len(queries) <= 128 and 0 < len(assessments) <= 64, 'bounded nonempty proposal required')
    require(type(evaluation_time) is int, 'explicit integer evaluation time required')
    rules, ids = [], set()
    for query in queries:
        name = query['id']
        require(isinstance(name, str) and name and name not in ids, 'duplicate/empty query ID')
        ids.add(name)
        require(all(isinstance(query[key], str) and query[key] for key in ('subject', 'predicate')), 'query selector must be explicit')
        rule = {'id': name, 'op': 'query', 'version': '0.1.0', 'allow_proposals': True,
                'subject': query['subject'], 'predicate': query['predicate']}
        if 'expected' in query:
            rule['requires_value'] = query['expected']
        rules.append(rule)
    query_ids = set(ids)
    for assessment in assessments:
        require(assessment['id'] not in ids and assessment['id'] and assessment['premises']
                and set(assessment['premises']) <= query_ids, 'invalid assessment/premise IDs')
        ids.add(assessment['id'])
        rules.append({'id': assessment['id'], 'op': 'all', 'version': '0.1.0',
                      'inputs': assessment['premises'], 'validation_cap': 'provisional'})
    context = {'source_type': 'LOCAL_SURROGATE_REASONING_TRIAL', 'versions': {
        'contract': 'admission-clauses/0.2.0', 'spec': 'MC-SPEC/0.4.20', 'ontology': 'mc-core/0.4.20.2',
        'core': 'mc-mvp-core/1.0.1', 'library': 'practitioner-proposal-library/0.1.0',
        'mapping': VERSION, 'visibility': 'mc-rules-visibility/1.0.1', 'policy': 'no-operational-authorization/1'},
        'rules': rules, 'reference_points': {}, 'order_domains': ['unordered-trial-proposals'],
        'completeness': {'scope': 'Only trial-model interpretation proposals, not world truth or complete report coverage',
            'declared_limits': ['Exact quote membership does not verify entailment', 'Interpretations remain provisional with model provenance',
                'No executable scenario, host applicability or authorization invented', 'No complete MC measurement receipt supplied',
                'Existing bounded core and MC-SPEC limitations remain'],
            'clock': 'Explicit logical evaluation time; timeless proposal scope [0,null), source dates retained in raw text', 'tiebreak': None}}
    history = History()
    history.append('context', context, record_time=0)
    source_envelopes = {}
    for extraction in extractions:
        source_id = extraction['source_id']
        require(source_id in packet['sources'], 'citation outside permitted source index')
        source = packet['sources'][source_id]
        quote = extraction['quote']
        require(isinstance(quote, str) and len(quote.strip()) >= 4 and quote in source['content'], 'quote must be an exact nonempty source substring')
        if source_id not in source_envelopes:
            envelope = 'source:' + digest(source)
            history.append('record', {'id': envelope, 'source': source_id,
                'custody': ['common-public-packet:' + packet['manifest']['packet_digest']],
                'raw_artifact': source_id, 'raw_content': source,
                'parser': {'id': 'common-mechanical-index', 'version': '1'}, 'assertions': []}, record_time=len(history.events))
            source_envelopes[source_id] = envelope
    seen = set()
    for extraction in extractions:
        require(extraction['id'] not in seen and extraction['id'], 'duplicate extraction ID')
        seen.add(extraction['id'])
        require(all(isinstance(extraction[key], str) and extraction[key] for key in ('subject', 'predicate')), 'extraction selector must be explicit')
        atom = {'id': 'proposal-atom:' + extraction['id'], 'subject': extraction['subject'], 'predicate': extraction['predicate'],
            'value': extraction['value'], 'valid_time': [0, None], 'order': {'domain': 'unordered-trial-proposals', 'key': 1},
            'provenance': 'asserted', 'qualifiers': {'availability': 'up', 'trust': 'unreported', 'freshness': 'fresh',
                'conflict': 'clear', 'observability': 'observable', 'validation': 'provisional', 'support': 'active'}}
        history.append('proposal', {'id': 'proposal-envelope:' + extraction['id'],
            'source_record': source_envelopes[extraction['source_id']], 'model': producer['model'],
            'model_version': producer['model_version'], 'prompt': producer['prompt'],
            'extraction_contract': 'mc-practitioner.source-cited-interpretation/0.1.0',
            'model_identity_basis': packet['runtime_config'].get('model_identity_basis', 'UNVERIFIED_DECLARATION'),
            'effort': producer['effort'], 'quote': extraction['quote'], 'interpretation': extraction,
            'assertions': [atom]}, record_time=len(history.events))
    world = Compiler().compile(history, evaluation_time=evaluation_time)
    snapshot_id = history.save_snapshot(world)
    summary = {}
    for key, row in world['assessments'].items():
        if row['dimensions']['conflict'] == 'contested':
            status = 'CONFLICTING_PROPOSALS'
        elif row['established']:
            status = 'PROVISIONALLY_SUPPORTED'
        elif row['dimensions']['support'] == 'withdrawn':
            status = 'CONTRADICTED_BY_CITED_PROPOSAL'
        else:
            status = 'UNRESOLVED'
        summary[key] = {'status': status, 'value': row['value'], 'dimensions': row['dimensions'],
            'interpretation_entailment': 'NOT_VALIDATED', 'source_scope': 'MODEL_PROPOSED_SOURCE_CONTENT',
            'applicability_certified': False, 'readiness_certified': False,
            'support_environments': row['support_environments'], 'receipt': row['receipt']}
    return {'schema_version': 'mc-practitioner.assistance.v1', 'adapter_version': VERSION,
        'core_revision': CORE_REVISION, 'packet_digest': packet['manifest']['packet_digest'],
        'runtime_verification': runtime_verification,
        'producer_identity_basis': packet['runtime_config'].get('model_identity_basis', 'UNVERIFIED_DECLARATION'),
        'proposal': proposal, 'history': {'format': 'mc-history/1', 'events': history.events}, 'world': world,
        'snapshot_id': snapshot_id, 'summary': summary,
        'projection': 'Named proposal-support view/0.1.0: core contested→conflict; established→provisional support; withdrawn→contradicted proposal; otherwise unresolved. No plan, scenario suitability or authorization is inferred in this view.',
        'compiler_call_trace': [{'operation': 'Compiler.compile', 'evaluation_time': evaluation_time}],
        'costs': {'mc_wall_time_ms': (perf_counter() - started) * 1000, 'model_extraction_cost': 'Included in reasoning-agent trial; report from actual runtime usage, not free preprocessing',
                  'model_tokens': None, 'model_cost_usd': None},
        'action': 'NOT_INVOKED', 'execution_ref': None,
        'qualification': 'Model-proposed interpretations; source quote matching is not entailment validation or operational authorization.'}


def save_assistance(native, output):
    root = Path(output)
    root.mkdir(parents=True, exist_ok=False)
    files = {'native.json': native, 'history.json': native['history'], 'world.json': semantic_body(native['world']),
             'summary.json': {'qualification': native['qualification'], 'summary': native['summary'], 'costs': native['costs']}}
    hashes = {}
    for name, value in files.items():
        raw = canonical(value) + b'\n'
        write_new(root / name, raw)
        hashes[name] = sha(raw)
    write_new(root / 'manifest.json', canonical({'schema_version': 'mc-practitioner.assistance-bundle.v1',
              'files': hashes, 'packet_digest': native['packet_digest'], 'action': 'NOT_INVOKED'}) + b'\n')
    return files['summary.json']
