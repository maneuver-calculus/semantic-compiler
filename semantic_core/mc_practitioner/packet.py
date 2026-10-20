"""Common public data preparation, not a semantic extraction or trial answer."""
import io
from pathlib import Path
import re
from time import perf_counter
import zipfile
from mc_adapter.release import canonical, digest, sha, loads, require, private_fields, check_orion

FILES = {'report.pdf', 'report.pages.txt', 'source-manifest.json', 'orion.zip', 'mission.json',
         'catalog.json', 'runtime-config.json', 'environment-overlay.json', 'effective-snapshot.json', 'task.md', 'source-records.jsonl'}
TASK = '''Use the supplied longform report, current ORION evidence, planning-only scenario metadata and mission constraints to produce the practitioner action package requested by mission.json. Read the real source material; no prepared answer or MC output replaces your reasoning. Recover behaviors and prerequisites with page citations, connect them to named environment records, compare behavioral coverage and gaps, and prioritize concrete next actions and bounded evidence requests. Separate proposed, fixture-validated, executable and operationally authorized statuses. Separate execution, effect, visibility and detection. Do not invent a completed attack chain, host posture, scenario capability or authorization. A scenario gap can justify a precise validation requirement, not a claimed executable scenario. Follow the mission's budgets and scope. Use the same output sections for both conditions; MC terminology is not required.

All ordinary evidence is in this packet. source-records.jsonl is a mechanical index of the same pages and JSON records, not semantic preprocessing. Paths embedded in metadata are provenance only: do not dereference them. The PDF governs disputed extraction. environment-overlay.json, if nonempty, is separately labeled controlled fixture evidence; it does not rewrite ORION source history. External retrieval, other trials, evaluator data and private source packages are not permitted trial evidence.
'''


def write_new(path, payload):
    with Path(path).open('xb') as stream:
        stream.write(payload)


def source_records(payloads):
    records = []
    text = payloads['report.pages.txt'].decode('utf-8-sig')
    pages = re.split(r'^===== PDF PAGE (\d+) =====\s*$', text, flags=re.MULTILINE)
    require(len(pages) > 2, 'page-addressable extraction markers missing')
    for index in range(1, len(pages), 2):
        records.append({'id': 'report:page:' + pages[index], 'kind': 'report_page',
                        'content': pages[index + 1], 'page': int(pages[index])})
    with zipfile.ZipFile(io.BytesIO(payloads['orion.zip'])) as archive:
        for member in sorted(archive.namelist()):
            if not member.endswith(('.json', '.jsonl')):
                continue
            raw = archive.read(member)
            rows = [loads(line) for line in raw.splitlines() if line.strip()] if member.endswith('.jsonl') else [loads(raw)]
            for number, row in enumerate(rows):
                identity = row.get('id', str(number)) if isinstance(row, dict) else str(number)
                records.append({'id': 'orion:' + member + '#' + str(identity), 'kind': 'orion_source_record',
                                'member': member, 'content': canonical(row).decode('utf-8')})
    for entry in loads(payloads['catalog.json']):
        records.append({'id': 'catalog:' + entry['scenario_id'], 'kind': 'planning_catalog',
                        'content': canonical(entry).decode('utf-8')})
    for name in ('mission.json', 'environment-overlay.json'):
        records.append({'id': name[:-5], 'kind': 'public_task_or_fixture', 'content': canonical(loads(payloads[name])).decode('utf-8')})
    require(len({row['id'] for row in records}) == len(records), 'duplicate public source ID')
    return records


def prepare_packet(*, sources, mission, catalog, orion, runtime_config, output, overlay=None, effective_snapshot=None):
    started = perf_counter()
    require(overlay is None, 'C1 overlay requires supervisor stage_c1 after C0 commitment')
    sources = Path(sources)
    sm = loads((sources / 'SOURCE_MANIFEST.json').read_bytes())
    require(Path(sm['local_pdf']).name == sm['local_pdf'], 'unsafe source PDF name')
    text_name = sm['common_preprocessing']['page_addressable_text']
    require(Path(text_name).name == text_name, 'unsafe extraction name')
    public_sm = {key: sm[key] for key in ('role', 'title', 'product_id', 'publication_date', 'page_count', 'local_pdf_sha256')}
    public_sm.update({'local_pdf': 'report.pdf', 'official_pdf_url': sm['primary_pdf_url_from_existing_source_integrity_record'],
        'common_preprocessing': {'library': sm['common_preprocessing']['library'], 'page_addressable_text': 'report.pages.txt',
            'page_addressable_text_sha256': sm['common_preprocessing']['page_addressable_text_sha256']}})
    payloads = {'report.pdf': (sources / sm['local_pdf']).read_bytes(),
                'report.pages.txt': (sources / text_name).read_bytes(),
                'source-manifest.json': canonical(public_sm) + b'\n', 'orion.zip': Path(orion).read_bytes(),
                'mission.json': Path(mission).read_bytes(), 'catalog.json': Path(catalog).read_bytes(),
                'runtime-config.json': canonical(runtime_config) + b'\n',
                'environment-overlay.json': canonical(overlay or {'source_type': 'DRY_RUN_STUB', 'changes': []}) + b'\n',
                'task.md': TASK.encode('utf-8')}
    require(sha(payloads['report.pdf']) == sm['local_pdf_sha256'], 'report PDF pin mismatch')
    require(sha(payloads['report.pages.txt']) == sm['common_preprocessing']['page_addressable_text_sha256'], 'extraction pin mismatch')
    check_orion(payloads['orion.zip'])
    mission_data = loads(payloads['mission.json'])
    snapshot = effective_snapshot or {'schema_version': 'pv.effective_snapshot.v1', 'checkpoint': 'C0',
        'case_id': mission_data['case_id'], 'orion_public_caller_zip_sha256': sha(payloads['orion.zip']),
        'additional_public_evidence': [], 'canonical_orion_mutation': False}
    require(snapshot['checkpoint'] == 'C0', 'initial packet must be C0')
    payloads['effective-snapshot.json'] = canonical(snapshot) + b'\n'
    require(mission_data['source']['report_sha256'] == sha(payloads['report.pdf'])
            and mission_data['source']['extraction_sha256'] == sha(payloads['report.pages.txt'])
            and mission_data['environment']['frontier_sha256'] == sha(payloads['orion.zip']), 'mission input pins differ')
    records = source_records(payloads)
    payloads['source-records.jsonl'] = b''.join(canonical(row) + b'\n' for row in records)
    manifest = {'schema_version': 'mc-practitioner.packet.v1', 'case_id': mission_data['case_id'],
        'checkpoint': 'C0',
        'source_role': sm['role'], 'files': {name: sha(value) for name, value in payloads.items()},
        'preparation': {'kind': 'COMMON_DETERMINISTIC_PREPARATION', 'semantic_extraction': False,
            'packet_build_wall_time_ms': (perf_counter() - started) * 1000,
            'upstream_pdf_extraction_wall_time_ms': None, 'upstream_pdf_extraction_cost_usd': None,
            'upstream_pdf_extraction_tokens': 0, 'unknown_cost_is_not_zero': True},
        'trial_status': 'NOT_RUN', 'answer_key_included': False}
    manifest['packet_digest'] = digest({'files': manifest['files'], 'case_id': manifest['case_id']})
    directory = Path(output)
    directory.mkdir(parents=True, exist_ok=False)
    for name, value in payloads.items():
        write_new(directory / name, value)
    write_new(directory / 'manifest.json', canonical(manifest) + b'\n')
    return load_packet(directory)


def load_packet(directory):
    root = Path(directory).absolute()
    for item in (root, *root.parents):
        require(not item.is_symlink() and not (getattr(item.lstat(), 'st_file_attributes', 0) & 0x400), 'linked packet path')
    require({p.name for p in root.iterdir()} == FILES | {'manifest.json'}, 'packet file set differs')
    for item in root.iterdir():
        require(item.is_file() and not item.is_symlink()
                and not (getattr(item.lstat(), 'st_file_attributes', 0) & 0x400), 'linked packet file')
    manifest = loads((root / 'manifest.json').read_bytes())
    require(manifest['schema_version'] == 'mc-practitioner.packet.v1' and set(manifest['files']) == FILES, 'invalid packet manifest')
    payloads = {name: (root / name).read_bytes() for name in FILES}
    require({name: sha(value) for name, value in payloads.items()} == manifest['files'], 'packet hash mismatch')
    require(manifest['packet_digest'] == digest({'files': manifest['files'], 'case_id': manifest['case_id']}), 'packet digest mismatch')
    for name in ('mission.json', 'catalog.json', 'environment-overlay.json', 'runtime-config.json'):
        private_fields(loads(payloads[name]))
    check_orion(payloads['orion.zip'])
    sm = loads(payloads['source-manifest.json'])
    require(sha(payloads['report.pdf']) == sm['local_pdf_sha256']
            and sha(payloads['report.pages.txt']) == sm['common_preprocessing']['page_addressable_text_sha256'], 'source manifest pin mismatch')
    require(set(sm) == {'role', 'title', 'product_id', 'publication_date', 'page_count', 'local_pdf_sha256',
                       'local_pdf', 'official_pdf_url', 'common_preprocessing'}, 'source metadata is not the scrubbed public allowlist')
    snapshot = loads(payloads['effective-snapshot.json'])
    require(snapshot['checkpoint'] == manifest['checkpoint'] and snapshot['case_id'] == manifest['case_id']
            and snapshot['orion_public_caller_zip_sha256'] == sha(payloads['orion.zip'])
            and snapshot['canonical_orion_mutation'] is False, 'effective snapshot mismatch')
    if manifest['checkpoint'] == 'C0':
        require(not snapshot['additional_public_evidence'] and loads(payloads['environment-overlay.json']) ==
                {'source_type': 'DRY_RUN_STUB', 'changes': []}, 'C0 contains future overlay')
    else:
        require(manifest['checkpoint'] == 'C1' and len(snapshot['additional_public_evidence']) == 1
            and snapshot['additional_public_evidence'][0]['sha256'] == sha(payloads['environment-overlay.json']), 'C1 overlay pin mismatch')
    indexed = [loads(line) for line in payloads['source-records.jsonl'].splitlines() if line]
    require(indexed == source_records(payloads), 'mechanical source index differs from raw public inputs')
    return {'manifest': manifest, 'payloads': payloads, 'sources': {record['id']: record for record in indexed},
            'runtime_config': loads(payloads['runtime-config.json'])}
