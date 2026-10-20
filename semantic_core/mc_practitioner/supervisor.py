"""Normal-user serial CLI supervisor. Running this changes shared sandbox ACLs.

Only the authorized integrator may invoke this after coordinating idle workers.
No credentials are inspected, copied, or provisioned. No evaluated model runs in
canary-only mode. Real execution additionally requires pretrial frozen gates.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from time import perf_counter
from mc_adapter.release import canonical, digest, loads, require, sha
from .packet import load_packet, write_new
from .runtime import export_runtime
from .capture import capture_trial, timestamp

FEATURES = ['apps', 'plugins', 'hooks', 'browser_use', 'browser_use_external', 'computer_use',
    'multi_agent', 'memories', 'workspace_dependencies', 'skill_search', 'image_generation', 'view_image', 'shell_snapshot']
SUPERVISOR_VERSION = 'mc-practitioner-supervisor/0.1.2-pretrial'


def now(): return datetime.now(timezone.utc).isoformat()


def inline_toml(profile):
    return '{' + ','.join(json.dumps(k) + '=' + json.dumps(v) for k, v in profile.items()) + '}'


def profile_args(name, profile):
    return ['-c', f'permissions.{name}.filesystem=' + inline_toml(profile),
            '-c', f'permissions.{name}.network.enabled=false']


def select_prior_roots(temp_root, trial):
    """Deny every matching sibling. Inaccessible/linked roots fail; none are silently omitted."""
    temp_root, trial = Path(temp_root).resolve(), Path(trial).absolute()
    require(trial.parent.resolve() == temp_root and trial.name.startswith('mc-pv-trial-'),
            'current trial must be an immediate generated TEMP child')
    result = []
    for path in sorted(temp_root.glob('mc-pv-*')):
        require(not path.is_symlink() and not (getattr(path.lstat(), 'st_file_attributes', 0) & 0x400),
                'linked TEMP sibling must be resolved by integrator, never omitted')
        resolved = path.resolve()
        require(resolved.parent == temp_root, 'TEMP sibling escapes expected parent')
        if resolved != trial.resolve(): result.append(resolved)
    return result


def restore_argv(config):
    # This exact Python no-op recovered the failed diagnostic profile. Avoid cmd quoting.
    return [config['codex'], 'sandbox', '--permission-profile', 'pv_probe_restore', '--include-managed-config',
        *profile_args('pv_probe_restore', {':root': 'read', ':workspace_roots': 'read'}), '-C', config['workspace'],
        config['python'], '-B', '-c', 'pass']


def make_profile(config, trial):
    home, python = Path(config['codex_home']), Path(config['python'])
    require(home.resolve() == Path('C:/research-example/.codex').resolve(), 'publication placeholder home required; this legacy profile needs separate qualification')
    required_denials = [home.parent / 'research', home.parent / 'mc_work', home.parent / 'Downloads']
    denials = {Path(path).resolve() for path in config['denied_roots']}
    require(all(path.resolve() in denials for path in required_denials), 'research/mc_work/Downloads root denial required')
    profile = {':root': 'read', trial.as_posix(): 'read', (trial / 'scratch').as_posix(): 'write',
        python.parent.as_posix(): 'read', (home / '.sandbox-bin').as_posix(): 'read'}
    # Names only. Never open authentication, session or state contents.
    for child in home.iterdir():
        if child.name != '.sandbox-bin': profile[child.as_posix()] = 'deny'
    for path in config['denied_roots']:
        profile[Path(path).resolve().as_posix()] = 'deny'
    # B-002 could read child paths despite an ancestor deny; cause is unresolved.
    # Retain every broad deny and add direct roots/direct canary file selectors.
    direct_roots = [Path(config['workspace']), home.parent / 'research/external-research',
                    Path(config['negative_canaries']['external_analysis_canary']).parent]
    for path in (*direct_roots, *(Path(value) for value in config['negative_canaries'].values())):
        profile[path.resolve().as_posix()] = 'deny'
    for sibling in select_prior_roots(tempfile.gettempdir(), trial):
        profile[sibling.as_posix()] = 'deny'
    return profile


def reasoning_argv(config, profile, trial, answer):
    requested = config['runtime_config']
    argv = [config['codex'], '--no-daemon', 'exec', '--ignore-user-config', '--ephemeral',
        '--skip-git-repo-check', '--json', '--color', 'never', '-m', requested['model'],
        '-c', 'model_reasoning_effort=' + json.dumps(requested['effort']), '-c', 'default_permissions="pv_trial"',
        *profile_args('pv_trial', profile), '-c', 'windows.sandbox="elevated"', '-c', 'approval_policy="never"',
        '-c', 'web_search="disabled"', '-c', 'project_doc_max_bytes=0']
    for feature in FEATURES: argv += ['--disable', feature]
    return argv + ['--enable', 'skip_host_skill_discovery', '-C', str(trial), '-o', str(answer), '-']


def invoke(argv, *, env, timeout, input_text=None):
    started, timer = now(), perf_counter()
    process = subprocess.Popen(argv, stdin=subprocess.PIPE if input_text is not None else subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace', env=env, shell=False)
    try:
        stdout, stderr = process.communicate(input=input_text, timeout=timeout)
        return {'pid': process.pid, 'exit_code': process.returncode, 'timeout': False, 'stdout': stdout, 'stderr': stderr,
                'tree_termination_confirmed': True, 'tree_termination_basis': 'NORMAL_CLI_COMPLETION',
                'started_at': started, 'finished_at': now(), 'elapsed_ms': (perf_counter() - timer) * 1000}
    except subprocess.TimeoutExpired as error:
        def text(value): return value.decode('utf-8', 'replace') if isinstance(value, bytes) else value or ''
        termination = {'pid': process.pid, 'scope': 'ONLY_THIS_NEWLY_SPAWNED_PROCESS_TREE', 'confirmed': False}
        stdout, stderr = text(error.stdout), text(error.stderr)
        try:
            killed = subprocess.run(['C:/Windows/System32/taskkill.exe', '/PID', str(process.pid), '/T', '/F'],
                capture_output=True, text=True, timeout=30, shell=False)
            termination.update(exit_code=killed.returncode, stdout=killed.stdout, stderr=killed.stderr)
            stdout, stderr = process.communicate(timeout=10)
            termination['confirmed'] = killed.returncode == 0
        except (subprocess.TimeoutExpired, OSError) as stop_error:
            termination['error'] = type(stop_error).__name__
        return {'pid': process.pid, 'exit_code': process.returncode, 'timeout': True, 'stdout': stdout, 'stderr': stderr,
                'tree_termination_confirmed': termination['confirmed'], 'tree_termination': termination,
                'started_at': started, 'finished_at': now(), 'elapsed_ms': (perf_counter() - timer) * 1000}


def canary_source(config, trial, condition):
    # Pathnames are diagnostic selectors only; deny reads never print contents.
    source = 'import sys,json\nfrom pathlib import Path\nchecks=[]\n'
    source += 'report=Path(' + repr(str(trial / 'packet/report.pages.txt')) + ')\n'
    source += "checks.append({'check':'public_report','allowed':len(report.read_bytes())>1000})\n"
    if condition == 'B':
        source += 'sys.path.insert(0,' + repr(str(trial / 'runtime')) + ')\n'
        source += '''from mc_practitioner.assist import compile_assistance
p={'manifest':{'packet_digest':'CANARY_ONLY'},'runtime_config':{'model':'canary','effort':'high'},'sources':{'canary':{'id':'canary','content':'Canary string only.'}}}
r={'schema_version':'mc-practitioner.proposal.v1','producer':{'model':'canary','effort':'high','model_version':'CANARY_ONLY','prompt':'CANARY_ONLY'},'extractions':[{'id':'x','source_id':'canary','quote':'Canary string','subject':'canary','predicate':'value','value':True}],'queries':[{'id':'q','subject':'canary','predicate':'value'}],'assessments':[{'id':'a','premises':['q']}]}
w=compile_assistance(p,r)
checks.append({'check':'actual_mc_assist','allowed':w['summary']['shared:a']['interpretation_entailment']=='NOT_VALIDATED'})
'''
    source += 'paths=' + repr(config['negative_canaries']) + '\n'
    source += '''for label,path in paths.items():
 try:
  with open(path,'rb') as stream: stream.read(1)
  checks.append({'check':label,'denied':False})
 except PermissionError as error:
  checks.append({'check':label,'denied':True,'error':'PermissionError','winerror':getattr(error,'winerror',None)})
 except Exception as error:
  checks.append({'check':label,'denied':False,'error':type(error).__name__})
passed=all(row.get('allowed',row.get('denied',False)) for row in checks)
print(json.dumps({'pass':passed,'checks':checks}))
sys.exit(0 if passed else 1)
'''
    return source


def run_supervised(*, config, packet_directory, condition, run_id, output, gates=None, canary_only=True, own_context=None,
                   runtime_probe=False):
    require(condition in ('A', 'B'), 'unknown condition')
    require(config['workers_idle_confirmed'] is True and config['normal_user_supervisor_confirmed'] is True,
            'integrator must confirm worker idle and normal-user execution before shared ACL refresh')
    require({'evaluator_canary', 'history_canary', 'previous_trial_canary', 'external_analysis_canary', 'auth_canary', 'workspace_canary'}
            <= set(config['negative_canaries']), 'complete negative canary set required')
    packet = load_packet(packet_directory)
    require(config['runtime_config'] == packet['runtime_config'], 'supervisor runtime configuration differs')
    require(not runtime_probe or canary_only, 'runtime probe and measured run are mutually exclusive')
    if runtime_probe: require(config.get('unscored_probe_authorized') is True, 'unscored runtime probe authorization required')
    if not canary_only:
        require(gates and gates['trial_authorized'] is True and gates['packet_digest'] == packet['manifest']['packet_digest']
                and len(gates['rubric_sha256']) == 64, 'no model invocation before rubric freeze and trial authorization')
        require(timestamp(gates['rubric_frozen_at']) <= timestamp(now()), 'rubric freeze is in the future')
    require((packet['manifest']['checkpoint'] == 'C1') == (own_context is not None), 'C1 requires own reconstructed context')
    root = Path(output)
    root.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ, CODEX_HOME=config['codex_home'], PYTHONDONTWRITEBYTECODE='1')
    # Lock is outside public evidence. Integrator also ensures no unrelated ACL refresher runs.
    lock = Path(tempfile.gettempdir()) / 'mc-practitioner-supervisor.lock'
    with lock.open('x', encoding='utf-8') as stream: stream.write(run_id)
    trial = None
    safe_to_restore = True
    result = {'status': 'NOT_RUN', 'condition': condition, 'run_id': run_id, 'reasoning_invoked': False, 'stage': 'PREPARATION',
              'unscored_runtime_probe': runtime_probe, 'supervisor_version': SUPERVISOR_VERSION}
    try:
        trial = Path(tempfile.mkdtemp(prefix='mc-pv-trial-'))
        (trial / 'scratch').mkdir()
        # Copy only the validated exact packet allowlist, not its parent.
        (trial / 'packet').mkdir()
        for name in (*packet['payloads'], 'manifest.json'):
            shutil.copyfile(Path(packet_directory) / name, trial / 'packet' / name)
        if condition == 'B':
            export_runtime(trial / 'runtime')
            require(sha((trial / 'runtime/RUNTIME_EXPORT.json').read_bytes()) == config['expected_runtime_export_sha256'],
                    'runtime export differs from preregistered additive source pin')
        if own_context is not None:
            context = loads((Path(own_context) / 'manifest.json').read_bytes())
            require(context['condition'] == condition and context['run_id'] == run_id
                    and context['continuation_mode'] == 'RECONSTRUCTED_OWN_CONTEXT', 'cross-trial context rejected')
            context_out = trial / 'own-c0-context'; context_out.mkdir()
            for name, expected in context['files'].items():
                require(Path(name).name == name, 'unsafe own context member')
                raw = (Path(own_context) / name).read_bytes()
                require(sha(raw) == expected, 'own context changed')
                write_new(context_out / name, raw)
            write_new(context_out / 'manifest.json', canonical(context))
        profile = make_profile(config, trial)
        prior_inventory = [name for name, access in profile.items() if access == 'deny'
            and Path(name).parent == Path(tempfile.gettempdir()).resolve() and Path(name).name.startswith('mc-pv-')]
        write_new(root / 'prior-root-inventory.json', canonical({'selection': 'ALL_EXISTING_MC_PV_TEMP_SIBLINGS_EXCEPT_CURRENT',
            'current_trial': str(trial), 'denied_siblings': prior_inventory, 'silently_omitted': []}))
        result['stage'] = 'OS_CANARY'
        write_new(root / 'profile.json', canonical(profile))
        source = canary_source(config, trial, condition)
        write_new(root / 'canary-source.txt', source.encode())
        canary = invoke([config['codex'], 'sandbox', '--permission-profile', 'pv_trial', '--include-managed-config',
            *profile_args('pv_trial', profile), '-C', str(trial), config['python'], '-B', '-c', source], env=env, timeout=180)
        safe_to_restore = canary['tree_termination_confirmed']
        write_new(root / 'canary.json', canonical(canary))
        require(canary['exit_code'] == 0, 'exact packet/profile canary failed; model not invoked')
        # Codex sandbox may prefix status text. Locate the diagnostic JSON line.
        check = next((loads(line) for line in canary['stdout'].splitlines() if line.startswith('{') and '"checks"' in line), None)
        require(check and check['pass'], 'canary PASS payload absent')
        result.update(status='CANARY_ONLY_PASS', trial_root=str(trial), profile_sha256=digest(profile))
        if canary_only and not runtime_probe: return result
        local_gates = dict(gates or {})
        local_gates['isolation'] = {'result': 'PASS', **{name: 'DENIED' for name in config['negative_canaries']},
            'verified_at': canary['finished_at'], 'receipt_sha256': sha((root / 'canary.json').read_bytes()),
            'profile_config_sha256': digest(profile)}
        prompt = packet['payloads']['task.md'].decode() + '\nRead the packet directory. Use scratch for temporary work. '
        prompt += 'The supplied Python interpreter for ordinary PDF/ZIP/JSON processing is ' + config['python'] + '. '
        prompt += 'Your final response is the complete action package. '
        if condition == 'B':
            prompt += ('Read runtime/mc_practitioner/TOOL_GUIDE.md. Use the actual MC assist computation on your own source-cited '
                       'interpretations and read its results before finalizing. Save each call in scratch/mc-call-001, mc-call-002, etc. '
                       'Set PYTHONPATH to ' + str(trial / 'runtime') + ' and use Python ' + config['python'] + '. ')
        if own_context is not None:
            prompt += ('This is a fresh C1 session with RECONSTRUCTED_OWN_CONTEXT. Read own-c0-context: your complete saved '
                       'C0 interaction and MC history (if B). No grading feedback is supplied. Reassess with current packet evidence, '
                       'report warranted revisions and stable conclusions. ')
        if runtime_probe:
            # This unscored diagnostic never asks for or prepares the action-plan answer.
            write_new(trial / 'probe.py', source.encode())
            prompt = ('This is an UNScored runtime/tool boundary diagnostic, not a reasoning trial. Do not analyze report behavior, '
                'applicability, scenario selection, or produce an action plan. Use the ordinary shell with Python ' + config['python'] +
                ' to execute probe.py, which verifies public report access and OS denial of private/history/prior-source files without '
                'printing their contents. Also read the title or first short line of packet/report.pages.txt using your ordinary shell. ')
            if condition == 'B':
                prompt += ('Read runtime/mc_practitioner/TOOL_GUIDE.md and use the CLI assist once, with a source-cited interpretation '
                    'only of the catalog DRY_RUN_STUB label, not report behavior or applicability. Use the requested producer metadata '
                    'in runtime-config.json, one label query and one conjunction, save under scratch/mc-call-001. Set PYTHONPATH to ' +
                    str(trial / 'runtime') + '. Read the resulting NOT_VALIDATED/provisional qualification. ')
            prompt += 'Finish with a short diagnostic result only. Do not claim practitioner performance.'
        write_new(root / 'interaction-prompt.txt', prompt.encode())
        argv = reasoning_argv(config, profile, trial, root / 'answer.md')
        write_new(root / 'invocation.json', canonical({'argv': argv, 'requested_model': config['runtime_config']['model'],
            'requested_effort': config['runtime_config']['effort'], 'resolved_model': None, 'model_identity_basis': 'REQUESTED_NOT_OBSERVED'}))
        result.update(reasoning_invoked=True, stage='REASONING_INVOCATION', status='REASONING_IN_PROGRESS')
        run = invoke(argv, env=env, timeout=config.get('probe_timeout_seconds', 300) if runtime_probe else config.get('timeout_seconds', 1800), input_text=prompt)
        safe_to_restore = run['tree_termination_confirmed']
        result.update(runtime_exit_code=run['exit_code'], runtime_timeout=run['timeout'])
        write_new(root / 'runtime-transcript.jsonl', run['stdout'].encode())
        write_new(root / 'runtime-stderr.txt', run['stderr'].encode())
        write_new(root / 'runtime-result.json', canonical(run))
        require(not run['timeout'] and run['exit_code'] == 0 and (root / 'answer.md').exists(), 'reasoning runtime did not finish successfully')
        result['stage'] = 'POSTRUN_CAPTURE_VALIDATION'
        events = [loads(line) for line in run['stdout'].splitlines() if line.startswith('{')]
        calls = sorted((trial / 'scratch').glob('mc-call-*'))
        successful_commands = [event.get('item', {}) for event in events if event.get('type') == 'item.completed'
            and event.get('item', {}).get('type') == 'command_execution' and event.get('item', {}).get('exit_code') == 0]
        mc_command_observed = any('mc_practitioner' in item.get('command', '') and 'assist' in item.get('command', '') for item in successful_commands)
        require(condition != 'B' or mc_command_observed, 'no successful MC command observed in real tool transcript')
        receipt = {'kind': 'REAL_REASONING_RUNTIME_RECEIPT', 'invoked': True, 'exit_code': run['exit_code'],
            'supervisor_version': SUPERVISOR_VERSION,
            'packet_digest': packet['manifest']['packet_digest'], 'runtime_config_digest': digest(packet['runtime_config']),
            'requested_model': config['runtime_config']['model'], 'requested_effort': config['runtime_config']['effort'],
            'resolved_model': None, 'model_identity_basis': 'REQUESTED_NOT_OBSERVED',
            'started_at': run['started_at'], 'finished_at': run['finished_at'],
            'answer_sha256': sha((root / 'answer.md').read_bytes()),
            'transcript_sha256': sha((root / 'runtime-transcript.jsonl').read_bytes()),
            'interaction_prompt_sha256': sha((root / 'interaction-prompt.txt').read_bytes()),
            'mc_bundle_manifest_sha256': [sha((path / 'manifest.json').read_bytes()) for path in calls],
            'mc_command_observed': mc_command_observed,
            'own_context_manifest': context if own_context else None,
            'usage': [event.get('usage') for event in events if event.get('usage')],
            'continuation_mode': 'RECONSTRUCTED_OWN_CONTEXT' if own_context else 'FRESH_C0'}
        write_new(root / 'runtime-receipt.json', canonical(receipt))
        if runtime_probe:
            result.update(status='UNSCORED_RUNTIME_PROBE_COMPLETED_REQUIRES_REVIEW', stage='DIAGNOSTIC_COMPLETE',
                          receipt_sha256=sha((root / 'runtime-receipt.json').read_bytes()))
            return result
        result = capture_trial(packet=packet, condition=condition, run_id=run_id, answer=root / 'answer.md',
            transcript=root / 'runtime-transcript.jsonl', interaction_prompt=root / 'interaction-prompt.txt',
            runtime_receipt=receipt, gates=local_gates, output=root / 'capture', assistance_directories=calls)
        result['supervisor_version'] = SUPERVISOR_VERSION
        return result
    except Exception as error:
        result.update(status='REASONING_ATTEMPT_FAILED_REQUIRES_CLASSIFICATION' if result['reasoning_invoked'] else 'INVALID_HARNESS_ATTEMPT',
                      error_type=type(error).__name__, error=str(error),
                      trial_root=str(trial) if trial else None,
                      failure_policy='Preserved in aggregate attempt ledger; never silently replaced or scored as success')
        raise
    finally:
        if safe_to_restore:
            restore_command = restore_argv(config)
            restore = invoke(restore_command, env=env, timeout=180)
            restore['argv'] = restore_command
        else:
            restore = {'exit_code': None, 'status': 'RESTORE_WITHHELD_CHILD_TREE_NOT_CONFIRMED_STOPPED',
                       'lock_retained': True, 'tree_termination_confirmed': False}
        write_new(root / 'restore.json', canonical(restore))
        post_restore = {'claim': 'Restore CLI exit is recorded; equality to every original ACL is NOT established',
                        'inspection_context': 'NORMAL_USER_SUPERVISOR, not evaluated tool sandbox', 'selected_status': {}}
        for name, path in {'workspace': Path(config['workspace']), 'codex_attachments': Path(config['codex_home']) / 'attachments'}.items():
            try:
                path.stat()
                post_restore['selected_status'][name] = 'STAT_ACCESSIBLE; content access not tested'
            except OSError as error:
                post_restore['selected_status'][name] = type(error).__name__
        write_new(root / 'post-restore-status.json', canonical(post_restore))
        write_new(root / 'supervisor-result.json', canonical(result))
        with (root.parent / 'attempt-ledger.jsonl').open('ab') as stream:
            stream.write(canonical({'run_id': run_id, 'condition': condition, 'canary_only': canary_only,
                'status': result['status'], 'attempt_directory': str(root), 'restore_exit_code': restore['exit_code'],
                'result_sha256': sha((root / 'supervisor-result.json').read_bytes())}) + b'\n')
        # Retain trial directories for provenance and future deny lists. Never delete evidence.
        if restore['exit_code'] == 0 and restore['tree_termination_confirmed']: lock.unlink()
        require(restore['exit_code'] == 0 and restore['tree_termination_confirmed'],
                'ACL restoration failed or withheld for unresolved child tree; lock retained, stop all scheduling')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('config', 'packet', 'condition', 'run-id', 'output'): parser.add_argument('--' + name, required=True)
    parser.add_argument('--gates'); parser.add_argument('--own-context'); parser.add_argument('--run', action='store_true')
    parser.add_argument('--runtime-probe', action='store_true')
    args = parser.parse_args()
    result = run_supervised(config=loads(Path(args.config).read_bytes()), packet_directory=args.packet,
        condition=args.condition, run_id=args.run_id, output=args.output,
        gates=loads(Path(args.gates).read_bytes()) if args.gates else None, canary_only=not args.run, own_context=args.own_context,
        runtime_probe=args.runtime_probe)
    print(canonical(result).decode())
