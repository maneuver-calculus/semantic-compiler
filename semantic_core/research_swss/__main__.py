"""Local Research SWSS commands; live state defaults outside synced source trees."""
import argparse
import os
import json
from pathlib import Path
import sys
import webbrowser

from .concepts import ingest_corpus_fixture
from .contracts import record
from .exchange import export_world, import_world
from .integration import ScriptedProvider
from .migration import migrate_ancestry
from .scenes import save_scene
from .server import create_server, refresh_into_account
from .store import ResearchStore
from .policy import RunAuthorization


def default_world():
    root = os.environ.get('LOCALAPPDATA')
    if root: return Path(root) / 'ResearchSWSS' / 'world'
    return Path.home() / '.local' / 'share' / 'ResearchSWSS' / 'world'


def seed_witness(store):
    """Explicit synthetic native qualification fixture, never research evidence."""
    try: store.receipt('fixture:shared-witness')
    except KeyError: pass
    else: return
    records = []
    for key, predicate, process in [('read', 'Read', 'P42'), ('connect', 'Connect', 'P42'),
                                    ('separate-connect', 'Connect', 'P43')]:
        text = f'SYNTHETIC witness fixture: {predicate} by process {process}; not an observed research claim.'
        source = record('source', 'fixture:source:' + key, {'text': text,
            'blob': store.put_blob(text.encode()), 'origin': 'synthetic:ancestry-qualified-witness:' + key,
            'inspected_extent': 'complete synthetic fixture', 'metadata': {'synthetic': True, 'purpose': 'bounded witness qualification'}})
        assertion = record('assertion', 'fixture:witness:' + key, {'text': text, 'role': 'synthetic_fixture',
            'status': 'source_statement', 'source_id': source['id'], 'anchor': {'start': 0, 'end': len(text)},
            'scope': {'synthetic': True, 'qualification': 'finite fixture only'},
            'native': {'subject': 'fixture', 'predicate': predicate, 'value': {'process': process}, 'valid_time': [0, 200]}},
            refs=[source['revision']])
        records.extend([source, assertion])
    result = store.commit('fixture:shared-witness', records, expected_head=store.head)
    if result['status'] != 'accepted': raise ValueError('witness fixture seed refused')


def initialize(store):
    result = ingest_corpus_fixture(store)
    if result['receipt']['status'] != 'accepted': raise ValueError('corpus initialization refused')
    result = migrate_ancestry(store)
    if result['receipt']['status'] != 'accepted': raise ValueError('Ancestry initialization refused')
    seed_witness(store)
    try: store.get('scene:owner')
    except KeyError: save_scene(store, 'model:mc-program', operation_id='initial-scene', route=['whole'],
                               next_start='Explore meaning, preservation and evidence')


def configured_provider(args, store):
    if bool(args.provider_config) != bool(args.authorization_file):
        raise ValueError('--provider-config and --authorization-file must be supplied together')
    if args.scripted and args.provider_config: raise ValueError('Choose a configured provider or the explicit scripted test double')
    if args.scripted: return ScriptedProvider(), None
    if not args.provider_config: return None, None
    from .codex_provider import CodexProvider
    config = json.loads(args.provider_config.read_text(encoding='utf-8'))
    auth_data = json.loads(args.authorization_file.read_text(encoding='utf-8'))
    if not isinstance(auth_data, dict): raise ValueError('Authorization requires a JSON object')
    authorization = RunAuthorization(**auth_data)
    if authorization.principal != 'owner': raise ValueError('The local private workspace requires owner authorization')
    return CodexProvider(config, store.directory / 'provider-captures'), authorization


def main(argv=None):
    parser = argparse.ArgumentParser(description='Research SWSS private local workspace (M1 bounded profile)')
    parser.add_argument('--world', type=Path, default=default_world(), help='live directory; default is machine-local, outside synced folders')
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('init', help='import synthetic examples and public-literature curator fixture; no model calls')
    serve = sub.add_parser('serve', help='serve the saved private world on exact loopback')
    serve.add_argument('--port', type=int, default=0)
    serve.add_argument('--open', action='store_true')
    serve.add_argument('--scripted', action='store_true', help='explicit excerpt-assembly test double; not live synthesis')
    serve.add_argument('--provider-config', type=Path, help='external machine-local Codex configuration; no default provider')
    serve.add_argument('--authorization-file', type=Path, help='external JSON RunAuthorization with exact persisted assertion scope and budgets')
    refresh = sub.add_parser('refresh', help='capture selected registered collection files; preserve earlier meanings')
    refresh.add_argument('--repository-id', required=True)
    refresh.add_argument('--root', type=Path, required=True, help='must match registered collection root; read-only')
    refresh.add_argument('--paths', nargs='+', required=True, help='selected safe repository-relative files')
    refresh.add_argument('--model-id', help='optional assertion account to integrate; requires explicit provider')
    refresh.add_argument('--expected-revision', help='exact selected model parent for integration')
    refresh.add_argument('--scripted', action='store_true', help='explicit integration test double')
    refresh.add_argument('--provider-config', type=Path)
    refresh.add_argument('--authorization-file', type=Path)
    export = sub.add_parser('export', help='complete permission-checked private restore package')
    export.add_argument('package', type=Path)
    restore = sub.add_parser('import', help='restore package into a new isolated --world directory')
    restore.add_argument('package', type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == 'import':
            import_world(args.package.read_bytes(), args.world)
            print('Restored isolated private world:', args.world)
            return 0
        store = ResearchStore(args.world)
        if args.command == 'init':
            initialize(store)
            print('Initialized pinned fixture workspace:', store.directory)
            print('Accounts are authored grounded candidates; no live synthesis was run.')
        elif args.command == 'refresh':
            import uuid
            if args.model_id and not args.expected_revision: raise ValueError('Integration requires --expected-revision')
            provider, authorization = configured_provider(args, store)
            result = refresh_into_account(store, args.root, repository_id=args.repository_id, paths=args.paths,
                        operation_id='refresh:' + str(uuid.uuid4()), model_id=args.model_id,
                        expected_revision=args.expected_revision, provider=provider, authorization=authorization)
            print(json.dumps(result, ensure_ascii=False, indent=2))
        elif args.command == 'export':
            if args.package.exists(): raise ValueError('Choose a new package path; existing exports are preserved')
            payload = export_world(store)
            with args.package.open('xb') as stream: stream.write(payload)
            print('Private restore package:', args.package)
        else:
            if not store.list_records('model'): raise ValueError('Initialize or import a world before serving')
            provider, authorization = configured_provider(args, store)
            server = create_server(store, port=args.port, provider=provider, authorization=authorization)
            print('Private workspace:', server.workspace_url, flush=True)
            print('Integration:', 'SCRIPTED TEST DOUBLE — excerpt assembly' if args.scripted else
                  'explicitly scoped configured provider' if provider else 'provider unconfigured', flush=True)
            if args.open: webbrowser.open(server.workspace_url)
            try: server.serve_forever()
            except KeyboardInterrupt: pass
            finally: server.server_close()
        return 0
    except (OSError, ValueError, PermissionError, TypeError) as error:
        print('Research SWSS:', error, file=sys.stderr)
        return 1


if __name__ == '__main__': raise SystemExit(main())
