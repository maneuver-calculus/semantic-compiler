"""Report-led review against the selected library. Semantic decisions belong to the agent."""
from hashlib import sha256
import json
import re
from functools import wraps
from copy import deepcopy
from zipfile import BadZipFile

from . import MappingCorpus, typed, typed_conditions as tc, typed_evidence
from .checks import check_passage, passage_id
from .errors import MappingError
from .tagging import text as nonempty


def _require(ok, code, stage='review'):
    if not ok:
        raise MappingError(code, stage)


def _sha(text):
    return sha256(text.encode('utf-8')).hexdigest()


def _validate_text(*values):
    for value in values:
        try:
            valid = nonempty(value) and '\x00' not in value and value.encode('utf-8')
        except UnicodeEncodeError:
            valid = False
        if not valid:
            raise MappingError('invalid-text', 'decode', 2)


def _source(text, mode, source_id, revision):
    if mode not in ('report', 'passage'):
        raise MappingError('invalid-mode', 'decode', 2)
    _validate_text(text, *(v for v in (source_id, revision) if v is not None))
    return dict(id=source_id, revision=revision, sha256=_sha(text))


def _warrant(text, source, start, end):
    """One exact interval in the complete edition, using campaign witness identity."""
    _require(type(start) is type(end) is int and 0 <= start < end <= len(text)
             and text[start:end].strip(), 'invalid-span', 'evidence')
    citation = 'input'
    edition = source['sha256']
    parser, locator = 'mc-text/1', 'text'
    w = passage_id(citation, edition, parser, locator, start, end)
    claim = dict(w=w, edition=edition, parser=parser, locator=locator, start=start, end=end,
                 block_sha256=edition, span_sha256=_sha(text[start:end]))
    check_passage({'id': citation}, claim)
    return claim


class _Library:
    """Exact definition and projection lookups. No transfer from unrelated active maps."""
    def __init__(self, corpus):
        try:
            self.reader = typed.Reader()
            active = typed_evidence.ActiveSelection(self.reader, corpus)
            self.source = corpus if corpus is not None else MappingCorpus()
            self._groups = getattr(active, 'groups', None)
            self.identity = dict(mapping=active.policy['mapping'], integrity=active.policy['integrity'],
                                 active=active.identity, qualification=active.policy['id'])
            auth = self.reader.data('authoring.json')
            self.definitions, self.records = {}, {}
            self.restrictions = self.reader.data('pair-boundaries.json')
            for name, (tid, fingerprint, batch) in auth['sources'].items():
                if tid in active.omit:
                    continue
                scope, records, reason = auth['decisions'][name]
                _require(set(records) == active.allowed.get((tid, name), set()),
                         'crosswalk-mismatch', 'selection')
                self.definitions[name] = dict(technique=tid, definition=name,
                    map_key=active.pins[tid]['key'], definition_sha256=fingerprint,
                    batch=batch, scope=scope, records=records, boundary_review=reason)
                for record in records:
                    self.records.setdefault(record, []).append(name)
        except MappingError:
            raise
        except FileNotFoundError:
            raise MappingError('restore-report-assets', 'selection', 3) from None
        except (ValueError, KeyError, TypeError, OSError, BadZipFile):
            raise MappingError('invalid-selection', 'selection') from None

    def groups(self):
        if self._groups is not None:
            yield from self._groups
        else:
            for _, atlas in self.source.items():
                yield from atlas['techniques']

    def describe(self, name):
        row = self.definitions.get(name)
        _require(row is not None, 'inactive-definition', 'selection')
        group, = self.source.atlas(row['technique'], row['map_key'])['techniques']
        core, = (c for c in group['cores'] if c['id'] == name)
        _require(tc.source_hash(core) == row['definition_sha256'], 'definition-drift', 'selection')
        return self.hit(row, core)

    def hit(self, row, core):
        records = [dict(id=r, **typed.render(self.reader._registry, self.reader._doc['records'][r]))
                   for r in row['records']]
        restrictions = [pair for pair in self.restrictions
                        if set(row['records']) & {pair['earlier'], pair['later']}
                        and pair['earlier'] in self.records and pair['later'] in self.records]
        result = {k: core[k] for k in tc.SOURCE_FIELDS}
        result.update(row, records=records, restrictions=restrictions)
        return result

    def resolve(self, definition, record=None):
        row = self.definitions.get(definition)
        _require(row is not None, 'inactive-definition', 'selection')
        _require(record is None or record in row['records'], 'unbound-record', 'selection')
        return dict(id=definition, map_key=row['map_key'],
                    definition_sha256=row['definition_sha256'])


def _operation(fn):
    """Public operations never copy untrusted values into diagnostics."""
    @wraps(fn)
    def checked(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except MappingError:
            raise
        except (ValueError, TypeError, KeyError, AttributeError, IndexError,
                OSError, BadZipFile, RecursionError):
            raise MappingError('check-report-inputs', fn.__name__) from None
    return checked


@_operation
def library(query=None, *, corpus=None):
    """List all bindings, or inspect P, m, Q for a specific definition or record."""
    _workflow()
    lib = _Library(corpus)
    if query is None:
        return dict(selection=lib.identity, definitions=lib.definitions, records=lib.records)
    names = [query] if query in lib.definitions else sorted(lib.records.get(query, ()))
    return dict(selection=lib.identity, results=[lib.describe(name) for name in names])


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, (list, dict)):
        for entry in value.values() if isinstance(value, dict) else value:
            yield from _strings(entry)


def _browse(lib, query, definition, record, offset, limit):
    if (sum(s is not None for s in (query, definition, record)) > 1
            or any(s is not None and not nonempty(s) for s in (query, definition, record))
            or type(offset) is not int or offset < 0 or type(limit) is not int or not 0 < limit <= 100):
        raise MappingError('invalid-lookup', 'lookup', 2)
    if definition or record:
        names = [definition] if definition else lib.records.get(record, ())
        _require(names, 'inactive-record', 'lookup')
        rows = [lib.describe(name) for name in sorted(names)]
    else:
        # Read the cores, never historical warrants or procedure descriptions.
        # Returned hits are navigation aids. They assign no semantics to input.
        term = (query or '').casefold()
        rows = []
        for group in lib.groups():
            for core in group['cores']:
                row = lib.definitions[core['id']]
                _require(tc.source_hash(core) == row['definition_sha256'], 'definition-drift', 'lookup')
                item = lib.hit(row, core)
                if not term or any(term in value.casefold() for value in _strings(item)):
                    rows.append(item)
        rows.sort(key=lambda x: x['definition'])
    return dict(selection=lib.identity, total=len(rows), offset=offset,
                next_offset=offset + limit if offset + limit < len(rows) else None,
                items=rows[offset:offset + limit])


def _resource(name, expected):
    from importlib.resources import files
    try:
        data = files('mc_atlas').joinpath('data', 'reports', name).read_bytes()
    except OSError:
        raise MappingError('restore-report-assets', 'selection', 3) from None
    _require(sha256(data).hexdigest() == expected, 'workflow-mismatch', 'selection')
    return data.decode('utf-8')


LOCK = '38779d514d6903d7bbb956f33029a16c479e75f843f5bcf1220c3829dcc5db65'


def _lock():
    return json.loads(_resource('workflow-lock.json', LOCK))


def schema():
    return json.loads(_resource('decisions.schema.json', _lock()['schema_sha256']))


def instructions():
    return _resource('AGENT-WORKFLOW.md', _lock()['workflow_sha256'])


def canonical(data):
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':'),
                       allow_nan=False) + '\n').encode('utf-8')


def _workflow():
    lock = _lock()
    instructions()
    schema()
    _require(typed_evidence.POLICY_SHA256 == lock['qualification_sha256'],
             'policy-drift', 'selection')
    return dict(id=lock['id'], sha256=lock['workflow_sha256'])


def _blocks(text):
    start, i = 0, 0
    while start < len(text):
        end = min(start + 4096, len(text))
        newline = text.find('\n', start, end)
        if newline != -1:
            end = newline + 1
        yield dict(id='b' + str(i), start=start, end=end, sha256=_sha(text[start:end]))
        start = end
        i += 1


@_operation
def prepare(text, *, mode, source_id=None, revision=None, corpus=None):
    """Inventory exact UTF-8 text without interpreting it."""
    source = _source(text, mode, source_id, revision)
    return dict(schema='mc-report-packet/1', mode=mode, source=source, workflow=_workflow(),
                selection=_Library(corpus).identity, blocks=list(_blocks(text)), status='awaiting-review')


def _check_schema(obj, name):
    if not isinstance(obj, dict) or obj.get('schema') != name:
        raise MappingError('unsupported-schema', 'decode', 2)


_LOOKUP = object()


def _bind(packet, text, corpus):
    _check_schema(packet, 'mc-report-packet/1')
    lib = _Library(corpus)
    _require(packet['workflow'] == _workflow(), 'workflow-drift', 'selection')
    _require(packet['selection'] == lib.identity, 'selection-drift', 'selection')
    _require(packet['status'] == 'awaiting-review' and packet['mode'] in ('report', 'passage'),
             'invalid-packet', 'packet')
    source = packet['source']
    _require(set(packet) == {'schema','mode','source','selection','workflow','blocks','status'}
             and set(source) == {'id','revision','sha256'}, 'invalid-packet', 'packet')
    if text is _LOOKUP:
        _validate_text(*(source[k] for k in ('id', 'revision') if source[k] is not None))
        _require(re.fullmatch('[0-9a-f]{64}', source['sha256'])
                 and isinstance(packet['blocks'], list) and packet['blocks'],
                 'invalid-packet', 'packet')
        cursor = 0
        for i, part in enumerate(packet['blocks']):
            _require(set(part) == {'id', 'start', 'end', 'sha256'} and part['id'] == f'b{i}'
                     and type(part['start']) is type(part['end']) is int
                     and part['start'] == cursor and cursor < part['end'] <= cursor + 4096
                     and re.fullmatch('[0-9a-f]{64}', part['sha256']), 'invalid-block', 'packet')
            cursor = part['end']
    else:
        exact = _source(text, packet['mode'], source['id'], source['revision'])
        _require(source == exact and canonical(packet['blocks']) == canonical(list(_blocks(text))),
                 'source-mismatch', 'evidence')
    return lib


@_operation
def inspect(packet, text, block, *, corpus=None):
    """Read a complete navigation block. This private operation reveals source text."""
    _bind(packet, text, corpus)
    for item in packet['blocks']:
        if item['id'] == block:
            return dict(item, text=text[item['start']:item['end']])
    raise MappingError('unknown-block', 'inspect', 2)


@_operation
def warrant(packet, text, start, end, *, corpus=None):
    """Bind an exact half-open character range, possibly across navigation blocks."""
    _bind(packet, text, corpus)
    return _warrant(text, packet['source'], start, end)


@_operation
def lookup(packet, *, query=None, definition=None, record=None, offset=0, corpus=None):
    """Browse the current definitions, including untyped alternatives, in pages of 50."""
    return _browse(_bind(packet, _LOOKUP, corpus), query, definition, record, offset, 50)


def _shape(obj, spec, defs):
    """Check the small closed vocabulary of constraints used by our pinned schema."""
    if '$ref' in spec:
        return _shape(obj, defs[spec['$ref'].split('/')[-1]], defs)
    if 'anyOf' in spec:
        return any(_shape(obj, option, defs) for option in spec['anyOf'])
    if 'const' in spec:
        return obj == spec['const']
    if 'enum' in spec:
        return obj in spec['enum']
    match spec['type']:
        case 'null':
            return obj is None
        case 'object':
            return (isinstance(obj, dict) and obj.keys() == set(spec['required'])
                    and all(_shape(obj[k], v, defs) for k, v in spec['properties'].items()))
        case 'array':
            return (isinstance(obj, list) and len(obj) >= spec.get('minItems', 0)
                    and all(_shape(item, spec['items'], defs) for item in obj)
                    and (not spec.get('uniqueItems') or len(set(obj)) == len(obj)))
        case 'string':
            return (nonempty(obj) and '\x00' not in obj and len(obj) <= spec.get('maxLength', len(obj))
                    and re.search(spec['pattern'].replace('$', r'\Z'), obj) is not None)
        case 'integer':
            return type(obj) is int and obj >= spec['minimum']
        case _:
            raise MappingError('unsupported-schema', 'review', 2)


def _unique(rows, field):
    result = {v[field]: v for v in rows}
    _require(len(result) == len(rows), 'duplicate-' + field)
    return result


def _finding(row, witnesses, lib, definitions):
    claims = _unique(row['claims'], 'w')
    _require(claims.keys() <= witnesses.keys(), 'missing-warrant')
    primary = row['mapping']
    supported = row['status'] == 'supported'
    _require(supported == (primary is not None) and (supported or row['issues']), 'invalid-disposition')
    _require(not supported or row['assertion'] in ('reported', 'quoted'), 'unsupported-assertion')
    _require((row['status'] == 'conflict') == (row['assertion'] == 'conflicting')
             and (row['status'] != 'conflict' or len(claims) > 1), 'invalid-conflict')
    seen = set()
    for target in ([primary] if primary else []) + row['candidates']:
        name, record = target['definition'], target['record']
        definitions[name] = lib.resolve(name, record)
        key = ('record', record) if record else ('definition', name)
        _require(key not in seen, 'duplicate-target')
        seen.add(key)
        refs = target['warrants']
        try:
            typed_evidence.validate_references(refs, claims, target['reason'], record or name)
        except ValueError:
            raise MappingError('unbound-warrant', 'review') from None
        if target is primary:
            _require(any(claims[w]['support'] == 'supported' and 'm' in claims[w]['elements']
                         for w in refs), 'unsupported-mechanism')
    evidence = [dict(w=w, start=witnesses[w]['start'], end=witnesses[w]['end'],
                     support=c['support'], elements=c['elements']) for w, c in claims.items()]
    return {k: v for k, v in row.items() if k != 'claims'} | dict(occurrence='unassessed', evidence=evidence)


def _review(packet, text, decisions, corpus):
    from bisect import bisect_right
    if decisions is None:
        raise MappingError('awaiting-review', 'review', 3)
    _check_schema(decisions, 'mc-report-decisions/1')
    spec = schema()
    _require(_shape(decisions, spec, spec['$defs']), 'check-decisions-schema')
    lib = _bind(packet, text, corpus)
    _require(tc.digest(packet) == decisions['packet_sha256'], 'packet-mismatch')
    witnesses = _unique(decisions['warrants'], 'w')
    for item in witnesses.values():
        _require(item == _warrant(text, packet['source'], item['start'], item['end']),
                 'witness-mismatch', 'evidence')
    findings = _unique(decisions['findings'], 'id')
    blocks = _unique(decisions['blocks'], 'id')
    touched = {b['id']: set() for b in packet['blocks']}
    _require(touched.keys() == blocks.keys(), 'incomplete-blocks')
    ends = [b['end'] for b in packet['blocks']]
    definitions, used, rows = {}, set(), []
    seen = set()
    for fid, finding in findings.items():
        # Shared context is valid, but a new local ID alone is not a new finding.
        content = tc.digest({k: v for k, v in finding.items() if k != 'id'})
        _require(content not in seen, 'duplicate-finding')
        seen.add(content)
        row = _finding(finding, witnesses, lib, definitions)
        rows.append(row)
        for e in row['evidence']:
            used.add(e['w'])
            for i in range(bisect_right(ends, e['start']), bisect_right(ends, e['end'] - 1) + 1):
                touched['b' + str(i)].add(fid)
    _require(used == witnesses.keys(), 'orphan-warrant')
    for block, ids in touched.items():
        status = blocks[block]['status']
        _require(set(blocks[block]['findings']) == ids and (status == 'background') == (not ids),
                 'block-evidence-mismatch')
        if status == 'unresolved':
            _require(any(findings[fid]['status'] != 'supported' for fid in ids), 'block-status-mismatch')
    rows.sort(key=lambda f: (min(e['start'] for e in f['evidence']), f['id']))
    return dict(schema='mc-report/1', mode=packet['mode'], source=packet['source'],
                selection=lib.identity, workflow=packet['workflow'], packet_sha256=tc.digest(packet),
                decisions_sha256=tc.digest(decisions), agent=decisions['agent'],
                definitions=[definitions[d] for d in sorted(definitions)], findings=rows)


@_operation
def validate(packet, text, decisions, *, corpus=None):
    doc = _review(packet, text, decisions, corpus)
    return dict(status='validated', packet_sha256=doc['packet_sha256'],
                decisions_sha256=doc['decisions_sha256'], count=len(doc['findings']))


@_operation
def export(packet, text, decisions, *, corpus=None):
    return deepcopy(_review(packet, text, decisions, corpus))


@_operation
def replay(packet, text, decisions, result, *, corpus=None):
    _check_schema(result, 'mc-report/1')
    expected = _review(packet, text, decisions, corpus)
    _require(canonical(result) == canonical(expected), 'result-mismatch', 'replay')
    return dict(status='matched', result_sha256=tc.digest(expected))


@_operation
def references(packet, text, decisions, result, *, definition=None, record=None, corpus=None):
    """Reverse qualified target links after revalidating the complete saved result."""
    replay(packet, text, decisions, result, corpus=corpus)
    defs = {item['id']: item for item in result['definitions']}
    links = []
    for finding in result['findings']:
        evidence = {item['w']: item for item in finding['evidence']}
        for role, targets in (('primary', [finding['mapping']]), ('candidate', finding['candidates'])):
            for target in targets:
                if (not target or definition is not None and target['definition'] != definition
                        or record is not None and target['record'] != record):
                    continue
                links.append(dict(source=result['source'], selection=result['selection'],
                                  mode=result['mode'], decisions_sha256=result['decisions_sha256'],
                                  finding=finding['id'], assertion=finding['assertion'], role=role,
                                  definition=defs[target['definition']], record=target['record'],
                                  reason=target['reason'], evidence=[evidence[w] for w in target['warrants']]))
    return deepcopy(links)
