"""Build unrun C0 public assets under WS5 ownership; no runtime invocation."""
from pathlib import Path
from mc_adapter.release import canonical, loads, sha
from .packet import prepare_packet, write_new
from .runtime import export_runtime


def build(output):
    workspace = Path(__file__).resolve().parents[2]
    evidence = workspace / 'excluded-research-fixtures/evidence/practitioner-value'
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    runtime_config = {'model': 'gpt-6-sol', 'effort': 'high', 'model_identity_basis': 'REQUESTED_NOT_OBSERVED',
        'resolved_model': None, 'fresh_session': True, 'continuation_protocol': 'C1_RECONSTRUCTED_OWN_CONTEXT',
        'web_search': 'disabled', 'ordinary_tools': ['shell_command'], 'condition_difference': 'B_ONLY_MC_TOOL',
        'wall_timeout_seconds': 1800, 'approval_policy': 'never', 'windows_sandbox': 'elevated',
        'disabled_features': ['apps', 'plugins', 'hooks', 'browser_use', 'browser_use_external', 'computer_use',
            'multi_agent', 'memories', 'workspace_dependencies', 'skill_search', 'image_generation', 'view_image', 'shell_snapshot']}
    packet = prepare_packet(sources=evidence / 'sources', mission=evidence / 'public/case-001-gunra-mission.json',
        catalog=evidence / 'public/case-001-scenario-catalog.json',
        orion=workspace / 'excluded-research-fixtures/cloud-import/ws3/derived/orion.zip',
        runtime_config=runtime_config, output=output / 'packet',
        effective_snapshot=loads((evidence / 'public/case-001-c0-effective-snapshot.json').read_bytes()))
    export = export_runtime(output / 'runtime')
    result = {'status': 'PUBLIC_INPUTS_PREPARED_TRIAL_NOT_RUN', 'packet_digest': packet['manifest']['packet_digest'],
        'source_records': len(packet['sources']), 'runtime_export_sha256': sha((output / 'runtime/RUNTIME_EXPORT.json').read_bytes()),
        'runtime_file_count': len(export['files']), 'all_files_are_explicit_allowlist': True,
        'c1_overlay_included': False, 'source_manifest_scrubbed': True}
    write_new(output / 'BUILD_RESULT.json', canonical(result) + b'\n')
    return result


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(); parser.add_argument('--output', required=True)
    print(canonical(build(parser.parse_args().output)).decode())
