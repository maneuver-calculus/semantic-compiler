"""Local adapters for the report review protocol. Only inspect renders source text."""
from pathlib import Path
import os
import json
import sys

from .errors import MappingError


def configure(subparsers):
    parser = subparsers.add_parser('report', help='prepare text for an agent and replay authored decisions')
    actions = parser.add_subparsers(dest='stage', required=True)
    actions.add_parser('instructions', help='show the installed agent procedure')
    actions.add_parser('schema', help='show the versioned decisions format')
    prep = actions.add_parser('prepare', help='inventory a UTF-8 source and create a pending packet')
    prep.add_argument('--mode', choices=('report', 'passage'), required=True)
    prep.add_argument('--source-id')
    prep.add_argument('--revision')
    prep.add_argument('source', help='UTF-8 file or - for standard input')
    prep.add_argument('packet', type=Path)
    lookup = actions.add_parser('lookup', help='inspect active MC definitions and typed alternatives')
    lookup.add_argument('packet', type=Path)
    choice = lookup.add_mutually_exclusive_group()
    for name in ('query', 'definition', 'record'):
        choice.add_argument('--' + name)
    lookup.add_argument('--offset', type=int, default=0)
    for stage, help_text in (
        ('inspect', 'read a private block with absolute offsets'),
        ('warrant', 'bind a character range to an exact edition'),
        ('validate', 'check a complete agent-authored ledger offline'),
        ('export', 'validate and print canonical report JSON'),
        ('replay', 'compare a saved report with a fresh export'),
    ):
        p = actions.add_parser(stage, help=help_text)
        p.add_argument('packet', type=Path)
        p.add_argument('source', help='UTF-8 file or - for standard input')
        if stage == 'inspect':
            p.add_argument('block')
        elif stage == 'warrant':
            p.add_argument('start', type=int)
            p.add_argument('end', type=int)
        else:
            p.add_argument('decisions', type=Path)
            if stage == 'replay':
                p.add_argument('result', type=Path)


def _read(path, role):
    try:
        raw = sys.stdin.buffer.read() if path == '-' else Path(path).read_bytes()
        return raw.decode('utf-8', 'strict')
    except UnicodeDecodeError:
        raise MappingError('invalid-text', 'decode', 2) from None
    except OSError:
        raise MappingError('check-' + role + '-file', 'decode', 3) from None


def _unique(pairs):
    if len(pairs) != len(dict(pairs)):
        raise MappingError('duplicate-json-key', 'decode', 2)
    return dict(pairs)


def _unsupported_number(_):
    raise MappingError('invalid-json-number', 'decode', 2)


def _load(path, role):
    try:
        return json.loads(_read(path, role), object_pairs_hook=_unique,
                          parse_float=_unsupported_number, parse_constant=_unsupported_number)
    except MappingError:
        raise
    except (ValueError, RecursionError):
        raise MappingError('invalid-' + role + '-json', 'decode', 2) from None


def _write(path, data):
    try:
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb') as output:
            output.write(data)
    except OSError:
        raise MappingError('choose-new-packet-path', 'output', 5) from None


def dispatch(args):
    from . import reports
    op = args.stage
    if op == 'instructions':
        sys.stdout.buffer.write(reports.instructions().encode('utf-8'))
        return
    if op == 'schema':
        result = reports.schema()
    elif op == 'prepare':
        result = reports.prepare(_read(args.source, 'source'), mode=args.mode,
                                 source_id=args.source_id, revision=args.revision)
        _write(args.packet, reports.canonical(result))
    else:
        packet = _load(args.packet, 'packet')
        if op == 'lookup':
            result = reports.lookup(packet, query=args.query, definition=args.definition,
                                    record=args.record, offset=args.offset)
        else:
            text = _read(args.source, 'source')
            if op == 'inspect':
                result = reports.inspect(packet, text, args.block)
            elif op == 'warrant':
                result = reports.warrant(packet, text, args.start, args.end)
            else:
                if not args.decisions.is_file():
                    raise MappingError('awaiting-review', 'review', 3)
                decisions = _load(args.decisions, 'decisions')
                if op == 'replay':
                    result = reports.replay(packet, text, decisions, _load(args.result, 'result'))
                else:
                    result = getattr(reports, op)(packet, text, decisions)
    sys.stdout.buffer.write(reports.canonical(result))
