"""Use an externally provisioned browser and the locked Node test modules."""
import os
from pathlib import Path
import sys
import tempfile
import subprocess

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT/'semantic_core'
sys.path.insert(0, str(CORE))
from mc_atlas import write_navigator, MappingCorpus


def check():
    modules = Path(os.environ['NODE_PATH']).resolve()
    chromium = os.environ['CHROMIUM']
    env = dict(os.environ, ATLAS_PLAYWRIGHT=str(modules/'playwright'), ATLAS_CHROMIUM=chromium)
    with tempfile.TemporaryDirectory() as t:
        out = Path(t)
        write_navigator(out/'small.html', root=None, enterprise=False)
        write_navigator(out/'demo.html', root=None, demo=True)
        write_navigator(out/'full.html', root=None)
        MappingCorpus().export('T1124', out/'preview.json')
        def browser(name, *args):
            subprocess.run(['node', ROOT/'release_tests/mapping'/name, *args], env=env, check=True, cwd=out)
        browser('check_navigator.cjs', out/'small.html', out/'demo.html', out/'preview.json')
        browser('check_enterprise.cjs', out/'full.html')
        for path in sorted((CORE/'mc_atlas/data/examples').glob('*/releases/*/map.html')):
            browser('check_rosters.cjs', path.parent)
    for flags in ([], ['--map-only']):
        subprocess.run([sys.executable, '-B', '-m', 'research_swss.tests.browser_journey',
                        '--browser', chromium, '--playwright-dir', modules, *flags], cwd=CORE, check=True)


if __name__ == '__main__':
    check()
