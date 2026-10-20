"""Supervisor-only staged delivery. Never expose other runs or grading to agents."""
from pathlib import Path
from mc_adapter.release import canonical, digest, loads, require, sha
from .packet import load_packet, source_records, write_new


def read_capture(directory):
    root = Path(directory)
    raw = (root / 'manifest.json').read_bytes()
    manifest = loads(raw)
    require(all(Path(name).name == name for name in manifest['files']), 'unsafe capture member')
    payloads = {name: (root / name).read_bytes() for name in manifest['files']}
    require({name: sha(value) for name, value in payloads.items()} == manifest['files'], 'capture changed')
    capture = loads(payloads['capture.json'])
    require(capture['status'] == 'CAPTURED_UNGRADED' and capture['checkpoint'] == 'C0', 'C0 capture required')
    return capture, payloads, sha(raw)


def stage_c1(*, c0_packet, own_capture, all_c0_commit, overlay, effective_snapshot, output):
    """Fresh C1 session seeded ONLY with its own complete C0 interaction.

    all_c0_commit is an evaluator-custody attestation of six completed and scored
    C0 runs. Only its digest is released; no scores or other answers are copied.
    """
    require(c0_packet['manifest']['checkpoint'] == 'C0', 'stage requires C0 packet')
    own, saved, own_hash = read_capture(own_capture)
    require(own['packet_digest'] == c0_packet['manifest']['packet_digest'], 'own C0 input differs')
    commit = all_c0_commit
    require(commit['schema_version'] == 'mc-practitioner.c0-batch-commit.v1'
            and commit['all_six_c0_completed_and_scored'] is True, 'all six C0 trials must complete and be scored before C1')
    rows = commit['captures']
    require(len(rows) == 6 and len({row['run_id'] for row in rows}) == 6
            and sum(row['condition'] == 'A' for row in rows) == 3
            and sum(row['condition'] == 'B' for row in rows) == 3, 'three independent C0 trials per condition required')
    require(any(row['run_id'] == own['run_id'] and row['condition'] == own['condition']
                and row['manifest_sha256'] == own_hash for row in rows), 'own C0 not in committed batch')
    snapshot_raw, overlay_raw = Path(effective_snapshot).read_bytes(), Path(overlay).read_bytes()
    snapshot = loads(snapshot_raw)
    require(snapshot['checkpoint'] == 'C1' and len(snapshot['additional_public_evidence']) == 1
            and snapshot['additional_public_evidence'][0]['sha256'] == sha(overlay_raw), 'unregistered C1 overlay')
    payloads = dict(c0_packet['payloads'])
    payloads.update({'environment-overlay.json': overlay_raw, 'effective-snapshot.json': snapshot_raw})
    payloads['source-records.jsonl'] = b''.join(canonical(row) + b'\n' for row in source_records(payloads))
    manifest = dict(c0_packet['manifest'])
    manifest.update({'checkpoint': 'C1', 'files': {name: sha(value) for name, value in payloads.items()}})
    manifest['packet_digest'] = digest({'files': manifest['files'], 'case_id': manifest['case_id']})
    root = Path(output)
    root.mkdir(parents=True, exist_ok=False)
    packet_dir = root / 'packet'
    packet_dir.mkdir()
    for name, value in payloads.items():
        write_new(packet_dir / name, value)
    write_new(packet_dir / 'manifest.json', canonical(manifest) + b'\n')
    context_dir = root / 'own-c0-context'
    context_dir.mkdir()
    # capture.json contains gate metadata; do not expose it to the trial.
    own_payloads = {name: value for name, value in saved.items()
        if name in ('answer.md', 'runtime-transcript.bin', 'interaction-prompt.txt') or name.startswith('mc-native-')}
    require({'answer.md', 'runtime-transcript.bin', 'interaction-prompt.txt'} <= set(own_payloads), 'complete own interaction missing')
    for name, value in own_payloads.items():
        write_new(context_dir / name, value)
    context_manifest = {'schema_version': 'mc-practitioner.own-context.v1', 'continuation_mode': 'RECONSTRUCTED_OWN_CONTEXT',
        'run_id': own['run_id'], 'condition': own['condition'], 'prior_packet_digest': own['packet_digest'],
        'prior_capture_manifest_sha256': own_hash, 'batch_commit_sha256': digest(commit),
        'files': {name: sha(value) for name, value in own_payloads.items()}, 'grading_feedback_included': False,
        'instructions': 'This fresh C1 session receives only its own saved C0 interaction. Reassess using the new scoped hypothetical lab evidence; explain warranted changes and stable conclusions. This is reconstructed context, not live session continuation.'}
    write_new(context_dir / 'manifest.json', canonical(context_manifest) + b'\n')
    return {'packet': load_packet(packet_dir), 'own_context': context_manifest}
