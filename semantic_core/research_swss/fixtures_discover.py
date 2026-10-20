"""Local read-only discovery helper. Never executes source-owned scripts."""
from pathlib import Path
import json
import os
import subprocess

SKIP = {'.git','node_modules','.lake','.venv','__pycache__','dist','build','.codex','.aws','.env.local'}


def discover(roots):
    found, errors = [], []
    for start in roots:
        root = Path(start)
        if not root.exists():
            errors.append({'path': str(root), 'reason': 'unavailable'})
            continue
        def error(exc):
            errors.append({'path': exc.filename, 'reason': str(exc)})
        for directory, dirs, files in os.walk(root, onerror=error):
            if '.git' in dirs or '.git' in files:
                proc = subprocess.run(['git','-c','core.fsmonitor=false','-C',directory,'config','--get','remote.origin.url'],capture_output=True,timeout=10)
                origin = proc.stdout.decode('utf-8','replace').strip()
                head = subprocess.run(['git','-C',directory,'rev-parse','HEAD'],capture_output=True,timeout=10).stdout.decode().strip()
                found.append({'root':directory,'origin':origin,'head':head})
            dirs[:] = [d for d in dirs if d not in SKIP]
    return {'repositories':found,'errors':errors}


if __name__ == '__main__':
    import sys
    print(json.dumps(discover(sys.argv[1:]), indent=2))
