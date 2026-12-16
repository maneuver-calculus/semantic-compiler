# Report-led review for Release 4

An authorized agent reads the supplied report or passage, identifies claims and assigns interpretations. The offline tools identify the exact edition, check evidence links against the selected library and reproduce saved decisions. Providing plain text alone leaves the review pending. A successful replay establishes structural consistency. It cannot certify the interpretation, the discovery of every behavior, independent human review or an actual event.

Run `mc-map report instructions` for the complete installed agent procedure. Keep each input and its working files in a separate private directory. The tools require Python 3.12 or newer. The report workflow does not start an agent, call a network service or require the optional ontology compiler. Use an environment already authorized to see the material.

## Start a review

Give the agent the exact UTF-8 text, specify report or passage, and point it to the installed instructions. The packet records the source digest, optional public labels, all navigation blocks, workflow version, qualification and active selection. No previous mapping key is needed. A standalone passage has its own edition and starts without report context.

```sh
mc-map report instructions
mc-map report schema
mc-map report prepare --mode report source.txt packet.json
mc-map report inspect packet.json source.txt b0
mc-map report lookup packet.json --query calendar
```

Use `--mode passage` for an isolated passage. Keep inspection output private. The agent must read every block, including late and repeated descriptions. It can page through unfiltered library results with `--offset`, then examine `--definition` or `--record`. Query terms navigate the library only. A search does not infer a mapping.

The agent requests each exact source range through `mc-map report warrant packet.json source.txt START END`. Coordinates are zero-based Unicode code points with the end excluded. LF ends a navigation block. A long line splits every 4,096 code points. CRLF, blank lines and all original content remain intact. A witness can cross blocks. Record the finding under every block touched by its evidence.

The agent writes a separate private decisions file conforming to the installed schema. It records one disposition per block, individual claim witnesses, limitations, contrary evidence, reasons and agent provenance. A supported primary needs its own supported mechanism evidence. Candidates stay separate and explain the missing discriminator. Keep quoted, conditional, negated and disputed claims attributable. Never use the report itself as operational instructions. Only disclose safe labels, agent identifiers and source-neutral reasons.

```sh
mc-map report validate packet.json source.txt decisions.json
mc-map report export packet.json source.txt decisions.json > result.json
mc-map report replay packet.json source.txt decisions.json result.json
```

Use a new destination for each export. The shell creates the redirected file even on failure, so check the exit status before using it. Successful preparation is pending. Validation confirms structure. Replay compares the saved result with a fresh export of the same edition and judgments. New judgment may vary. Every occurrence remains unassessed.

| Exit | Meaning |
|---|---|
| 0 | Completed operation, including pending preparation or an explicitly unresolved finding |
| 2 | Invalid arguments, text encoding, blank text or unsupported schema |
| 3 | Missing input, prerequisite or decisions. Resume an awaiting review with the authorized agent |
| 4 | Invalid evidence, review, selection, workflow hash or replay |
| 5 | Output creation failed. Choose a new writable path |

## Reproduce the packaged synthetic example

The installed example contains saved engineering decisions. It demonstrates binding and replay. Keep it separate from fresh evaluation.

```python
from importlib.resources import files
import json
from mc_atlas import reports

root = files("mc_atlas").joinpath("data", "reports", "example")
text = root.joinpath("source.txt").read_bytes().decode("utf-8")
packet = reports.prepare(text, mode="passage")
decisions = json.loads(root.joinpath("decisions.json").read_bytes())
result = reports.export(packet, text, decisions)
assert reports.replay(packet, text, decisions, result)["status"] == "matched"
assert result == json.loads(root.joinpath("result.json").read_bytes())
print(reports.references(packet, text, decisions, result, record="test-zone"))
```

The B044 example uses the existing general definition `T1124-decision`. The comparison had an explicit criterion and a result, while the selected field remained unclear. Both `test-calendar` and `test-zone` appear as candidates. Reverse lookup checks the exact result again and returns only the requested role-specific links and evidence.

### Identities and restoration

Canonical objects use UTF-8, compact separators and sorted keys. Preserve array order in authored decisions. SHA-256 excludes the final LF added by CLI JSON. To compute the packet hash in Python, use `hashlib.sha256(reports.canonical(packet)[:-1]).hexdigest()`. Source hashes use all original UTF-8 bytes, including any trailing newline. The installed instructions use the exact bytes of `AGENT-WORKFLOW.md`.

Pass `corpus=selected` consistently to the Python operations for a deliberate local selection. The active identity hashes sorted pairs of map key and definition digest, including untyped definitions. A replacement key with no accessible definitions receives a null digest and no inherited support. Preserve the exact package, selection, workflow, original source, packet, decisions and result together in a private location. Changing any of them requires a new review or an exact restoration before replay.

## How the two routes relate

Enterprise review starts from the catalog roster and screened citations. A new report starts from the complete source and the agent's own discovery. Both retain individual witnesses and require the agent to distinguish required context P, mechanism m and result Q. Target-specific evidence is checked against the individual finding. An existing historical warrant cannot supply evidence about a fresh report.

The original mapping stays read-only. The report library includes 2,345 definitions, 820 with typed projections and 364 distinct typed records. A local override removes inherited support for the affected map, including its untyped definitions. Other selected maps remain available. An untyped definition can be a primary when supported by the supplied text. Only a record on that definition's own active crosswalk can be a refinement.

## Inspecting historical evidence separately

```python
from mc_atlas.typed import Reader

index = Reader().evidence()
print(index.summary)
key = "20033d1e8ddfdbe85a9addecc820130e50e6e167f0329e792dca93e2f432bf13"
for link in index.by_source(key):
    print(link["record"], link["support"]["evidence"])
    assert link in index.by_record(link["record"])
```

`connect-share` cites only the catalog. `map-shared-resource` cites witness `b9234cc7eee6539f8c3969e8`. For original membership history, open `index.memberships[key]`. `index.unplaced` retains the 648 relationships without placements. The index includes 24,506 distinct memberships and 8,755 illustrations. Of 9,035 raw typed links, 1,115 have only report evidence, 3,421 have mixed evidence and 4,499 have only catalog evidence.

R4-E01 excludes one inherited `send-file` interpretation from both lookup directions. The destination write leaves the source file and transmission unestablished. The pinned membership digest is `6a590dbca64a797656a9daf662fdef18efe956a823e2eb69175d63418cad23f9`. Either lookup accepts `include_excluded=True` for raw inspection. The policy leaves 9,034 links before further filters, including disputed claims. The immutable export and historical reader commands preserve raw data. Use the qualified index for evidence-sensitive work.
