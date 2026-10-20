"""Supervisor-side capture gates. This records enforcement evidence; it is not a sandbox."""
from datetime import datetime
from pathlib import Path
from mc_adapter.release import canonical, digest, sha, loads, require
from .packet import write_new


def timestamp(value):
    result = datetime.fromisoformat(value.replace('Z', '+00:00'))
    require(result.tzinfo is not None, 'capture timestamps require UTC offset')
    return result


def load_assistance(directory, packet_digest):
    root = Path(directory)
    manifest_bytes = (root / 'manifest.json').read_bytes()
    manifest = loads(manifest_bytes)
    require(manifest['schema_version'] == 'mc-practitioner.assistance-bundle.v1'
            and manifest['packet_digest'] == packet_digest, 'MC bundle belongs to another packet')
    require(set(manifest['files']) == {'native.json', 'history.json', 'world.json', 'summary.json'}, 'invalid MC bundle file set')
    for name, expected in manifest['files'].items():
        require(sha((root / name).read_bytes()) == expected, 'MC artifact differs')
    native = loads((root / 'native.json').read_bytes())
    require(native['compiler_call_trace'] and native['action'] == 'NOT_INVOKED', 'missing MC call trace')
    return {'manifest_sha256': sha(manifest_bytes), 'manifest': manifest, 'native': native}


def capture_trial(*, packet, condition, run_id, answer, transcript, interaction_prompt, runtime_receipt, gates,
                  output, assistance_directories=()):
    """Call only in evaluator custody AFTER a real isolated reasoning run.

    The trusted supervisor must produce the receipts from actual runtime/canary
    evidence. Passing these fields is not itself a demonstration of isolation.
    """
    require(condition in ('A', 'B') and isinstance(run_id, str) and run_id, 'invalid condition/run ID')
    packet_digest = packet['manifest']['packet_digest']
    require(gates['schema_version'] == 'mc-practitioner.gates.v1' and gates['packet_digest'] == packet_digest
            and gates['trial_authorized'] is True, 'pretrial authorization/packet gate missing')
    require(len(gates['rubric_sha256']) == 64, 'frozen rubric digest required; rubric contents must stay private')
    isolation = gates['isolation']
    require(isolation['result'] == 'PASS' and all(isolation[key] == 'DENIED' for key in
            ('evaluator_canary', 'history_canary', 'previous_trial_canary')), 'actual boundary canary gate not passed')
    require(len(isolation['receipt_sha256']) == 64 and len(isolation['profile_config_sha256']) == 64, 'isolation evidence digests required')
    config = packet['runtime_config']
    require(runtime_receipt['kind'] == 'REAL_REASONING_RUNTIME_RECEIPT'
            and runtime_receipt['invoked'] is True and runtime_receipt['exit_code'] == 0, 'real successful reasoning invocation not evidenced')
    require(runtime_receipt['packet_digest'] == packet_digest
            and runtime_receipt['runtime_config_digest'] == digest(config), 'runtime configuration/packet differs')
    require(runtime_receipt['requested_model'] == config['model']
            and runtime_receipt['requested_effort'] == config['effort'], 'requested model/effort differs')
    if packet['manifest']['checkpoint'] == 'C1':
        context = runtime_receipt['own_context_manifest']
        require(runtime_receipt['continuation_mode'] == 'RECONSTRUCTED_OWN_CONTEXT'
                and context['condition'] == condition and context['run_id'] == run_id,
                'C1 own-context provenance missing or cross-trial')
    start, end = timestamp(runtime_receipt['started_at']), timestamp(runtime_receipt['finished_at'])
    require(timestamp(gates['rubric_frozen_at']) <= start <= end
            and timestamp(isolation['verified_at']) <= start, 'trial predates rubric freeze or isolation verification')
    raw_answer, raw_transcript = Path(answer).read_bytes(), Path(transcript).read_bytes()
    raw_prompt = Path(interaction_prompt).read_bytes()
    require(raw_answer.strip() and raw_transcript.strip(), 'empty answer or runtime transcript')
    require(sha(raw_answer) == runtime_receipt['answer_sha256']
            and sha(raw_transcript) == runtime_receipt['transcript_sha256'], 'answer/transcript hashes differ from runtime receipt')
    require(sha(raw_prompt) == runtime_receipt['interaction_prompt_sha256'], 'interaction prompt hash differs')
    calls = [load_assistance(path, packet_digest) for path in assistance_directories]
    require(bool(calls) == (condition == 'B'), 'A must not use MC; B requires actual recorded MC assistance')
    require(condition != 'B' or runtime_receipt['mc_command_observed'] is True, 'actual MC command absent from transcript')
    require(sorted(call['manifest_sha256'] for call in calls) == sorted(runtime_receipt['mc_bundle_manifest_sha256']),
            'MC bundles are not bound to this runtime receipt')
    result = {'schema_version': 'mc-practitioner.capture.v1', 'run_id': run_id, 'condition': condition,
        'checkpoint': packet['manifest']['checkpoint'],
        'status': 'CAPTURED_UNGRADED', 'practitioner_value': 'NOT_YET_EVALUATED', 'packet_digest': packet_digest,
        'runtime_receipt': runtime_receipt, 'pretrial_gates': gates, 'mc_used': bool(calls),
        'mc_calls': [{'manifest_sha256': call['manifest_sha256'], 'core_revision': call['native']['core_revision'],
                      'snapshot_id': call['native']['snapshot_id'], 'costs': call['native']['costs']} for call in calls],
        'costs': {'common_preparation': packet['manifest']['preparation'],
            'trial_wall_time_ms': (end - start).total_seconds() * 1000,
            'runtime_usage_as_observed': runtime_receipt.get('usage'),
            'mc_tool_wall_time_ms': sum(call['native']['costs']['mc_wall_time_ms'] for call in calls),
            'extraction_model_cost_scope': 'Included in actual trial model usage; no free semantic preprocessing'},
        'claims': {'real_execution_provider_performance': False, 'live_control_validation': False,
                   'practitioner_usability_measured': False, 'human_time_savings_measured': False},
        'receipt_trust_boundary': 'External trusted supervisor attests runtime and deny enforcement; this serializer does not enforce an OS boundary.'}
    root = Path(output)
    root.mkdir(parents=True, exist_ok=False)
    payloads = {'capture.json': canonical(result) + b'\n', 'answer.md': raw_answer, 'runtime-transcript.bin': raw_transcript,
                'interaction-prompt.txt': raw_prompt}
    for index, call in enumerate(calls, 1):
        payloads['mc-native-' + str(index) + '.json'] = canonical(call['native']) + b'\n'
    for name, value in payloads.items():
        write_new(root / name, value)
    write_new(root / 'manifest.json', canonical({'files': {name: sha(value) for name, value in payloads.items()},
              'packet_digest': packet_digest, 'status': 'CAPTURED_UNGRADED'}) + b'\n')
    return result
