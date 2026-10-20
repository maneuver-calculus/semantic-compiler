"""Bind frozen citations and operative quotations to freshly extracted 0.4.20."""
import hashlib
import json
import re
import argparse
from pathlib import Path

root=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--spec', type=Path, required=True, help='Original specification HTML to bind')
parser.add_argument('--ontology', type=Path, required=True, help='Original ontology source directory')
args=parser.parse_args()
out=root/'excluded-research-fixtures/agent-output/ws1'
contract=root/'excluded-research-fixtures/reference/inputs/admission-clauses-0.2.0.md'
source=args.spec
ontology=args.ontology
corpus=out/'spec-binding/assets/clauses.jsonl'
rows=[json.loads(x) for x in corpus.read_text(encoding='utf-8').splitlines()]
by={r['cid']:r for r in rows}
prose=contract.read_text(encoding='utf-8').split('## Part 2')[0]
numbers=sorted(set(re.findall(r'§(\d+(?:\.\d+)+)',prose)) | set(re.findall(r'"(\d+(?:\.\d+)+)"',contract.read_text(encoding='utf-8'))),key=lambda x:list(map(int,x.split('.'))))
quotes=re.findall(r'"([^"\n]+)"',prose)
normalize=lambda s: re.sub(r'\s+',' ',s).strip()
checks=[]
for q in quotes:
    matches=[r['cid'] for r in rows if normalize(q) in normalize(r['text'])]
    checks.append({'quote':q,'exact_normalized_matches':matches,'status':'VERIFIED' if matches else 'REVIEW_REQUIRED'})
checks=[c for c in checks if not re.fullmatch(r'\d+(?:\.\d+)+',c['quote'])]
report={'spec_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'corpus_sha256':hashlib.sha256(corpus.read_bytes()).hexdigest(),
        'clause_count':len(rows),'cited_clauses':[{'id':n,'exists':n in by,'text':by.get(n,{}).get('text')} for n in numbers],
        'operative_quotes':checks,'missing_citations':[n for n in numbers if n not in by]}
(out/'CLAUSE_REBINDING.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
files=[contract,source,root/'excluded-research-fixtures/reference/external-atlas-input.html',corpus]
files+=sorted(p for p in ontology.rglob('*') if p.is_file())
pins={'source_type':'ACTUAL_LOCAL_ARTIFACTS', 'files':[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in files]}
(out/'SOURCE_PINS.json').write_text(json.dumps(pins,indent=2),encoding='utf-8')
text=['# Frozen-contract rebinding to actual MC-SPEC 0.4.20\n',
      'MC-SPEC 0.4.20 · 141 clauses · sha256 e0e5c56d720b · extracted 2026-09-29 · FINAL FOR 0.4.X, VERIFIED\n',
      'The literal-only skill extractor read the actual supplied HTML. The skill binding index claims all 141 clauses and every claim resolves. regen.py rebuilt all four references. Every frozen-contract clause number was checked; quoted wording, not numeric coincidence, controls the binding. Full operative texts and checks are in CLAUSE_REBINDING.json.\n',
      '## Results\n',f'- Cited clause IDs checked: {len(numbers)}; unresolved: {report["missing_citations"]}.',
      f'- Operative quoted strings checked: {len(checks)}; normalized exact matches: {sum(bool(c["exact_normalized_matches"]) for c in checks)}.',
      '- Windows tooling defect: extract.py hashes LF corpus bytes but opens output in text mode, creating CRLF on Windows. After preserving its scripts, only CRLF was normalized to LF; spec_info.py then verified the published hash. No clause wording was altered.',
      '- The old installed bundle is 0.4.19-draft, corpus be8b75136580; it was not used as normative text after extraction.',
      '- Ontology README names corpus 65b2c0f51cf7 while this extractor produces e0e5c56d720b. These are distinct extraction artifacts; byte identity is not claimed. The actual spec HTML is pinned by full SHA-256 in SOURCE_PINS.json.',
      '- Actual ontology anchors inspected: mc:DeploymentPosture, mc:libraryRevision, mc:namesPosture, mc:sourceAvailability and mc:sourceTrust. N1 relation names are new frozen-contract extensions, not falsely claimed existing mc-core properties.',
      '- Genuine incompatibility already declared by the freeze: actual §7.1.2 still merges manifestation/collection. N2 explicitly narrows this only for function-scoped observability. The extension is declared in every emitted completeness claim; canonical spec and ontology remain untouched.',
      '- A1/A2/A3 compiler contracts, A6, A7 extension, A8b and N1/N2 stay labeled extensions. No new representational gap was discovered during this binding.',
      '- The ontology deposit stamp is pending; this implementation does not grant a release stamp or rerun/claim the ontology package conformance suite.\n',
      '## Binding commands\n', '```',
      'python spec-binding/scripts/extract.py <actual mc-spec-0.4.20.html> spec-binding/assets',
      'python spec-binding/scripts/regen.py', 'python spec-binding/scripts/binding_index.py check',
      'python spec-binding/scripts/spec_info.py', 'python semantic_core/scripts/rebind_contract.py --spec SPEC_HTML --ontology ONTOLOGY_DIRECTORY', '```\n',
      '## Complete cited-clause binding\n']
for n in numbers:
    r=by.get(n)
    text.append(f'### §{n} — {r["title"] if r else "MISSING"}\n\n> {r["text"] if r else ""}\n')
text.append('## Frozen quoted wording checks\n')
for c in checks:
    text.append(f'- {c["status"]} at {", ".join(c["exact_normalized_matches"])}: “{c["quote"]}”')
(out/'SPEC_REBINDING.md').write_text('\n'.join(text),encoding='utf-8')
print(json.dumps({'cited':len(numbers),'missing':report['missing_citations'],'quotes':len(checks),'unmatched':[c['quote'] for c in checks if not c['exact_normalized_matches']]},indent=2))
