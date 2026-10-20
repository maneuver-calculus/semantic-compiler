"""Extract the byte-pinned, reviewed pure computeLab oracle, separate from engine."""
import hashlib
import json
import re
import subprocess
import argparse
from pathlib import Path

root = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--node', default='node', help='Node.js executable for the pinned teaching oracle')
args = parser.parse_args()
source = root / 'excluded-research-fixtures/reference/external-atlas-input.html'
raw = source.read_bytes()
assert hashlib.sha256(raw).hexdigest() == '182a453853f9aadd4f8665c315e75f7f6e7a4d6e2c11c0fe6e1ace90faa9d563'
text = raw.decode('utf-8')
function = text[text.index('function computeLab(settings){'):text.index('\nlet LAB=computeLab')]
steps = re.search(r'function applyLabStep\(i\)\{\s*const steps=(\[.*?\]);', text, re.S).group(1)
node = args.node
# Only the reviewed pure teaching function and its literal five settings run.
program = 'const vm=require("vm"); const data=' + json.dumps(function+'\n'+steps+'.map(s=>({settings:s,statuses:Object.fromEntries(computeLab(s).nodes.map(n=>[n.id,n.status])),blocked:computeLab(s).blocked}))') + '; console.log(JSON.stringify(vm.runInNewContext(data,Object.create(null),{timeout:1000})))'
rows = json.loads(subprocess.check_output([str(node), '-e', program], text=True))
output = {'source_sha256':hashlib.sha256(raw).hexdigest(), 'source':'Atlas computeLab', 'steps':rows}
(root/'semantic_core/tests/s17_oracle.json').write_text(json.dumps(output,indent=2),encoding='utf-8')
print(json.dumps(output,indent=2))
