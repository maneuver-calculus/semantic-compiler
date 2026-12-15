"""Exclusive artifacts and a hash-linked journal; explicit A and B paths."""
from pathlib import Path
from .release import canonical, digest, sha, loads, require, load_release, validate_transition


def verify_bundle(directory):
    root = Path(directory)
    journal = loads((root / 'journal.json').read_bytes())
    require(journal['format'] == 'mc-adapter.journal/1', 'unsupported journal')
    previous = '0' * 64
    for index, event in enumerate(journal['events']):
        body = {key: value for key, value in event.items() if key != 'sha256'}
        require(event['previous'] == previous and event['sequence'] == index + 1
                and event['sha256'] == digest(body), 'journal chain tampering')
        previous = event['sha256']
    require(bool(journal['events']), 'empty journal')
    last = journal['events'][-1]
    require({p.name for p in root.iterdir()} == set(last['artifacts']) | {'journal.json'}, 'bundle file set changed')
    for name, expected in last['artifacts'].items():
        require(Path(name).name == name, 'unsafe artifact name')
        file = root / name
        require(file.is_file() and not file.is_symlink()
                and not (getattr(file.lstat(), 'st_file_attributes', 0) & 0x400), 'linked artifact')
        require(sha(file.read_bytes()) == expected, 'artifact tampering: ' + name)
    return journal


def read_bundle(directory):
    journal = verify_bundle(directory)
    return {name[:-5]: loads((Path(directory) / name).read_bytes())
            for name in journal['events'][-1]['artifacts'] if name.endswith('.json')} | {'journal': journal}


def capture_run(*, condition, release_directory, output_directory, run_id, evaluation_time, previous_output=None,
                execution_action='NOT_INVOKED', baseline_capture=None):
    require(condition in ('A', 'B') and isinstance(run_id, str) and bool(run_id), 'invalid condition/run ID')
    require(execution_action == 'NOT_INVOKED', 'dry-run transport does not accept or execute execution provider actions')
    release = load_release(release_directory)
    data = release.data
    prior = read_bundle(previous_output) if previous_output else None
    require(bool(prior) == (data['checkpoint_id'] == 'C1'), 'C1 requires this condition prior bundle')
    if prior:
        previous_capture = prior['capture']
        require(previous_capture['condition'] == condition and previous_capture['run_id'] == run_id
                and previous_capture['mission_id'] == data['mission_id'] and previous_capture['checkpoint_id'] == 'C0', 'prior condition/run mismatch')
        require(previous_capture['input_digest'] == digest(prior['current-input']), 'prior input digest mismatch')
        require(prior['request']['evaluation_time'] == evaluation_time, 'evaluation time changed across checkpoints')
        validate_transition(prior['current-input'], data)
    else:
        previous_capture = None
    request = {'condition': condition, 'run_id': run_id, 'mission_id': data['mission_id'],
               'checkpoint_id': data['checkpoint_id'], 'input_digest': release.input_digest,
               'evaluation_time': evaluation_time, 'output_task': data['control']['output_task'],
               'source_type': 'DRY_RUN_STUB'}
    artifacts = {'request.json': request, 'current-input.json': data, 'release-manifest.json': release.manifest}
    if condition == 'A':
        require(callable(baseline_capture), 'Condition A requires an explicit baseline_capture callable. See DEPENDENCIES.md.')
        capture_value = baseline_capture(data, 'A', run_id, previous_capture)
        require(not prior or previous_capture['producer'] == capture_value['producer'], 'baseline producer changed')
        artifacts['native.json'] = {'schema_version': 'mc-adapter.baseline-native.v1', 'source_type': 'DRY_RUN_STUB',
                                   'compiler_call_trace': [], 'results': capture_value['results'],
                                   'producer': capture_value['producer']}
    else:
        from mc_mvp import History
        from .adapter import compile_world, make_capture, semantic_body
        history = History.read(Path(previous_output) / 'history.json') if prior else None
        session = compile_world(release, evaluation_time=evaluation_time, history=history,
            previous_world=prior['world'] if prior else None, previous_release=prior['current-input'] if prior else None)
        capture_value = make_capture(session, run_id, previous_capture)
        require(not prior or prior['native']['core_revision'] == session.native['core_revision'], 'core identity changed')
        artifacts.update({'native.json': session.native, 'world.json': semantic_body(session.native['world']),
                          'history.json': {'format': 'mc-history/1', 'events': session.history.events}})
    artifacts['capture.json'] = capture_value
    payloads = {name: canonical(value) + b'\n' for name, value in artifacts.items()}
    prior_events = prior['journal']['events'] if prior else []
    event = {'sequence': len(prior_events) + 1, 'previous': prior_events[-1]['sha256'] if prior else '0' * 64,
        'request': request, 'frontier': data['orion'], 'producer': capture_value['producer'],
        'semantic_versions': artifacts['world.json']['versions'] if condition == 'B' else None,
        'execution_action': execution_action, 'execution_ref': None,
        'synthetic_execution_reports': [{'observation_ref': 'observation:' + o['observation_id'], 'source_id': o['source_id'],
                                        'reported_execution': o['execution'], 'raw_envelope_sha256': digest(o)}
                                       for o in data['synthetic']['observations']],
        'artifacts': {name: sha(payload) for name, payload in payloads.items()}}
    event['sha256'] = digest(event)
    payloads['journal.json'] = canonical({'format': 'mc-adapter.journal/1', 'events': prior_events + [event]}) + b'\n'
    output = Path(output_directory)
    output.mkdir(parents=True, exist_ok=False)
    for name, payload in payloads.items():
        with (output / name).open('xb') as stream:
            stream.write(payload)
    verify_bundle(output)
    return capture_value
