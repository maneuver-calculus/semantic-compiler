"""Run the byte-unchanged WS2 suite with outputs isolated from its initial audit."""
import hashlib
import importlib.util
import json
import shutil
from pathlib import Path

root=Path(__file__).resolve().parents[2]
original=root/'excluded-research-fixtures/agent-output/ws2'
output=root/'excluded-research-fixtures/agent-output/ws1/repair-round1/author-ws2-rerun'
output.mkdir(parents=True,exist_ok=True)
(output/'spec/assets').mkdir(parents=True,exist_ok=True)
shutil.copyfile(original/'spec/assets/MANIFEST.json',output/'spec/assets/MANIFEST.json')
source=original/'run_conformance.py'
before=hashlib.sha256(source.read_bytes()).hexdigest()
spec=importlib.util.spec_from_file_location('unchanged_ws2_conformance',source)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
# The test source, ROOT, CORE, expectations and test selection are unchanged.
# HERE only determines where the harness writes its reports/fixture evidence.
module.HERE=output
exit_code=module.main()
after=hashlib.sha256(source.read_bytes()).hexdigest()
assert before==after
pins=json.loads((output.parent/'INITIAL_PINS.json').read_text(encoding='utf-8'))['initial_ws2']
changed=[path for path,expected in pins.items() if hashlib.sha256((original/path).read_bytes()).hexdigest()!=expected]
assert not changed,changed
(output/'ISOLATION_RECEIPT.json').write_text(json.dumps({'unchanged_test_source_sha256':before,
    'output_root_override_only':str(output),'initial_ws2_files_checked':len(pins),'initial_ws2_unchanged':not changed,
    'independent_reaudit':False,'suite_exit_code':exit_code},indent=2),encoding='utf-8')
raise SystemExit(exit_code)
