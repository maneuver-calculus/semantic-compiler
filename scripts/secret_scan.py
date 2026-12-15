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


def scan(binary, pin, export, repo=None, revision=None, parent=None):
    binary = Path(binary).resolve(strict=True)
    if hashlib.sha256(binary.read_bytes()).hexdigest() != pin:
        raise ValueError('scanner mismatch')
    env = {'PATH': os.environ['PATH'], 'GIT_NO_REPLACE_OBJECTS': '1', 'GIT_NO_LAZY_FETCH': '1'}
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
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
                                '--ignore-gitleaks-allow', '--redact=100', '--no-banner',
                                '--exit-code', '19', '--report-path', report],
                               env=env, cwd=root, capture_output=True, timeout=180)
            if p.returncode not in (0, 19) or b' ERR ' in p.stderr or b' WRN ' in p.stderr:
                raise ValueError('incomplete secret scan')
            rows = json.loads(report.read_bytes())
            if not isinstance(rows, list) or bool(rows) != (p.returncode == 19):
                raise ValueError('invalid secret report')
            checked = {}
            for row in rows:
                path = (export / row['File']).resolve()
                if (not path.is_relative_to(export.resolve()) or row['RuleID'] != 'generic-api-key'
                        or row['Commit'] not in ('', revision) or row['StartLine'] != row['EndLine']):
                    raise ValueError('unresolved secret')
                if path not in checked:
                    raw = path.read_bytes()
                    if hashlib.sha256(raw).hexdigest() not in DATA:
                        raise ValueError('unreviewed secret')
                    checked[path] = raw.decode().splitlines()
                line = checked[path][row['StartLine'] - 1].strip()
                if not re.fullmatch(r'"(?:key|[^"]*API\.md)": "[a-zA-Z0-9_-]+",?', line):
                    raise ValueError('unreviewed field')
