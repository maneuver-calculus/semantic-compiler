"""Pinned Gitleaks with a narrow review of false positives on published data fields."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

# Generic-key detector flags existing content hashes and bibliography keys.
# Require the precise reviewed bytes AND a single JSON field. No rule silencing.
DATA = {
    '70b578966c871ceb0002491e4f5ff983f185f2720145071c22807ca27190073a',
    '07929cd3640e8c96bed82fffc596a3ab3644240d69462a13bfa93883c647b430',
    'e0857fdeb49d8e5c575f1781ece0a5ad659450720d21e84874213f4d04511968',
    '959370a8c097cc07ebd113a20389bba87fa2a370fe4071668e8d04dcde6feb97',
    '541b4bb5d9879ca306407684ebf1c43bc79171d22ee03a8fb3645abc6c24b7fe',
    '739c9b12c1d1bfa221162eb67bf9ebc97457300fb6eb92b821505d8af17dc6e5',
    '63fd8ab770b11fdfe61a86907a01adf9c30ebafcb8690ea0164069222fe84904',
}

# These two inventories repeat public content digests from the pinned Enterprise
# manifest. Accept only the matching field on its original line in these exact files.
ATLAS = Path("semantic_core/mc_atlas/data")
SELECTION = ATLAS / "r4/selection.json"
PLACEMENTS = ATLAS / "r4/placements.jsonl"
MAPPING_FILES = {
    SELECTION: "26aebb0b7f4988a0e0757b48841e80e5a80617230269ac60cabac2870806941f",
    PLACEMENTS: "b0cfcf0f327a215e840e67ba8a8d65d50017b05bb70904f4c92f38b24e92b972",
}


# The example uses a published placement identity. The three JSON fixtures
# use map digests from the Enterprise manifest. Pin file, line and exact hit.
REPORT_FIELDS = {
    Path("REPORTS.md"): (
        "cab2a6349062c8d1a27aa62b97be37885f2e2a1d7f101bffe1c3d2d852483018",
        {81}, 2, 73, 'key = "REDACTED"'),
    Path("release_tests/mapping/fixture-ledger.json"): (
        "9a91e99fde7a46e5bddcec5be0de9a0598c85d4b0175557982465036518385fc",
        {21, 36, 48, 62, 74, 241, 253, 264, 275, 286, 297, 308, 320},
        11, 86, 'map_key": "REDACTED"'),
    ATLAS / "reports/qualification.json": (
        "1f90924b72bded4e0bcf343bd865023a782acfe9274d24b2f564d59a7b08a77b",
        {12}, 7, 82, 'map_key": "REDACTED"'),
    ATLAS / "reports/example/result.json": (
        "b763e8b49c47737d57fd851defc482b29f7ca920e5efeca93068467d84756cb2",
        {1}, 301, 375, 'map_key":"REDACTED"'),
}


def check_report_hit(relative, raw, row):
    digest, lines, start, end, match = REPORT_FIELDS[relative]
    if (hashlib.sha256(raw).hexdigest() != digest or row["StartLine"] not in lines
            or row["EndLine"] != row["StartLine"] or row["RuleID"] != "generic-api-key"
            or (row["StartColumn"], row["EndColumn"], row["Match"]) != (start, end, match)):
        raise ValueError("unreviewed report field")


def mapping_fields(export, relative, raw):
    if hashlib.sha256(raw).hexdigest() != MAPPING_FILES[relative]:
        raise ValueError("unreviewed mapping bytes")
    source = (export / ATLAS / "enterprise-manifest.json").read_bytes()
    if hashlib.sha256(source).hexdigest() != "959370a8c097cc07ebd113a20389bba87fa2a370fe4071668e8d04dcde6feb97":
        raise ValueError("unexpected mapping reference")
    published = {k:v["key"] for k,v in json.loads(source)["entries"].items()}
    fields = {}
    if relative == SELECTION:
        if {k:v["key"] for k,v in json.loads(raw)["maps"].items()} != published:
            raise ValueError("selection differs from published references")
        known = set(published.values())
        for i,line in enumerate(raw.splitlines(), 1):
            match = re.fullmatch(rb'   "key": "([0-9a-f]{64})",', line)
            if match and match[1].decode() in known:
                fields[i] = "selection"
    else:
        for i,line in enumerate(raw.splitlines(), 1):
            row = json.loads(line)
            if line.count(b'key":"') != 1 or row["map_key"] != published[row["technique"]]:
                raise ValueError("placement differs from published reference")
            fields[i] = "placement"
    return fields


def check_mapping_hit(fields, row):
    # A scanner chunk can end inside the digest or start inside the field name.
    # Unknown matches and all other fields on the same line still stop the scan.
    field = fields.get(row["StartLine"])
    hit = row["Match"]
    if field == "selection" and hit == 'key": "REDACTED"':
        return
    if field == "placement" and re.fullmatch(r'(?:map_|ap_|_)?key":"REDACTED"?', hit):
        return
    raise ValueError("unreviewed mapping field")


def check_coverage(result, kind):
    # The pinned scanner may exit successfully even when its Git subprocess failed.
    log = re.sub(rb"\x1b\[[0-9;]*m", b"", result.stderr)
    if result.returncode not in (0, 19) or re.search(rb"\b(?:ERR|FTL|FATAL)\b", log):
        raise ValueError("incomplete secret scan")
    for line in log.splitlines():
        if b' WRN ' in line and not (result.returncode == 19 and re.search(rb' WRN leaks found: [0-9]+$',line)):
            raise ValueError("secret scan warning")
    if kind == "git" and re.findall(rb"\b(\d+) commits? scanned\b", log) != [b"1"]:
        raise ValueError("expected one scanned outgoing commit")


def scan(binary, pin, export, repo=None, revision=None, parent=None):
    binary = Path(binary).resolve(strict=True)
    if hashlib.sha256(binary.read_bytes()).hexdigest() != pin:
        raise ValueError('scanner mismatch')
    env = {'PATH': os.environ['PATH'], 'GIT_NO_REPLACE_OBJECTS': '1', 'GIT_NO_LAZY_FETCH': '1'}
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        env.update(HOME=temp, GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT='0')
        config = root / 'rules.toml'
        config.write_text('[extend]\nuseDefault = true\n')
        ignore = root / 'empty'
        ignore.touch()
        jobs = [['dir', str(export)]]
        if repo:
            jobs.append(['git', '--log-opts=' + parent + '..' + revision, str(repo)])
        for job in jobs:
            report = root / (job[0] + '.json')
            p = subprocess.run([binary, *job, '--config', config, '--gitleaks-ignore-path', ignore,
                                '--ignore-gitleaks-allow', '--redact=100', '--no-banner', '--no-color',
                                '--exit-code', '19', '--report-path', report],
                               env=env, cwd=root, capture_output=True, timeout=180)
            check_coverage(p, job[0])
            rows = json.loads(report.read_bytes())
            if not isinstance(rows, list) or bool(rows) != (p.returncode == 19):
                raise ValueError('invalid secret report')
            checked = {}
            mapped = {}
            export_root = export.resolve()
            for row in rows:
                path = (export / row['File']).resolve()
                if (not path.is_relative_to(export_root) or row['RuleID'] != 'generic-api-key'
                        or row['Commit'] not in ('', revision) or row['StartLine'] != row['EndLine']):
                    raise ValueError('unresolved secret')
                relative = path.relative_to(export_root)
                if relative in REPORT_FIELDS:
                    check_report_hit(relative, path.read_bytes(), row)
                    continue
                if relative in MAPPING_FILES:
                    if path not in mapped:
                        mapped[path] = mapping_fields(export_root, relative, path.read_bytes())
                    check_mapping_hit(mapped[path], row)
                    continue
                if path not in checked:
                    raw = path.read_bytes()
                    if hashlib.sha256(raw).hexdigest() not in DATA:
                        raise ValueError('unreviewed secret')
                    checked[path] = raw.decode().splitlines()
                line = checked[path][row['StartLine'] - 1].strip()
                if not re.fullmatch(r'"(?:key|[^"]*API\.md)": "[a-zA-Z0-9_-]+",?', line):
                    raise ValueError('unreviewed field')
