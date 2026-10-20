# Research SWSS — M1

A private local research workspace over one `WorldSession` history. It opens a maintained conceptual account, preserves exact source versions and meanings, and keeps synthesis, organization, author decisions and checked use distinguishable.

Application identity: **`research-swss-app/0.1-m1`**; restore format: **`research-world/0.1-m1`**. The native compiler remains **1.0.1**. This package does not promote yardstick v026 or certify general MC semantics. See the [bounded executable profile](PROFILE.md) and [publication fixture scope](fixtures/README.md).

## Open a workspace without model calls

From the repository root with Python 3.12 or newer:

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'semantic_core')
$env:PYTHONDONTWRITEBYTECODE = '1'
python -B -m research_swss init
python -B -m research_swss serve --open
```

Default Windows state is `%LOCALAPPDATA%/ResearchSWSS/world`, outside the synced source tree. On other platforms the default is `~/.local/share/ResearchSWSS/world`. Use `--world <directory>` **before** the command to select another world. Initialization imports the invented corpus, public-literature ancestry derivative and synthetic witness inputs. It makes no provider call. The opening corpus account is authored engineering fixture prose, visibly labeled as candidate.

The browser receives a fresh local capability on each server start. Keep its opening URL private. The server listens only on exact IPv4 loopback, enforces Host/Origin and capability checks, treats source text as inert data, and accepts allowlisted structured operations. Stop the terminal process with Ctrl+C; restarting restores the saved scene from canonical history.

The workspace supports source capture, a separate unrelated question, source/revision inspection, candidate bridges, source-specific separation with attachment preview, compensating undo, exact author wording, checked/hypothetical witness examples, explicit adoption of a newer account, and private restoration. Organization never grants equivalence, support, scientific approval or definition authority. Meaning changes require their exact author decision.

The conceptual map is the opening view. Select a question area to follow its exact scoped sources, or the central question to read its working account. The left rail opens research tools; the side inspector retains complete source and revision details. **Linear reading** exposes the full reading and working route. 

## Provider configuration and budgets

Ordinary serving leaves generation unconfigured. `serve --scripted` enables the conspicuously labeled excerpt-assembly test double for engineering demonstrations only. It is not evidence of useful synthesis.

A live run requires an installed authenticated Codex executable, Windows process containment, a machine-local provider file and a separate explicit disclosure authorization file. Do not put authentication material or machine configuration in tracked source.

```json
{"codex":"<absolute installed executable>","codex_home":"<existing authenticated Codex home>","model":"<authorized model>","effort":"medium"}
```

```json
{"authorization_id":"<unique approved run>","assertion_ids":["<exact permitted assertion ID>"],"max_calls":3,"max_tokens":32000,"max_seconds":300}
```

```powershell
python -B -m research_swss serve --provider-config <local-config.json> --authorization-file <local-authorization.json> --open
```

The worker reserves budget through the same canonical write authority, includes failed costs, reauthorizes the complete outgoing closure, and refuses a broader prior account or exhausted/unknown budget. A pending interrupted dispatch remains pending until its outcome is reconciled; it is never blindly repeated. The provider disables tools/environment access, verifies effective configuration, records exact input/output, and retains observed token usage. The authorization includes every assertion referenced by the prior account and its provenance. Limits are observed-token limits; provider-internal billing is not fully visible.

No live provider run is included as evidence for the synthetic publication fixture. Live generation requires a separately configured and explicitly authorized run.

## Refresh, export and restore

Refresh reads selected files under an already registered repository root. The shipped synthetic origins are demonstration identifiers; refresh requires a separately registered real collection with an explicit root. It records a new manifest and source versions, nominates complete paragraphs as candidates, retains earlier meanings and reports conservative stale impacts when exact dependencies are unknown.

```powershell
python -B -m research_swss refresh --repository-id <registered-id> --root <registered-root> --paths README.md docs/example.md
python -B -m research_swss export <new-package.zip>
python -B -m research_swss --world <new-isolated-directory> import <new-package.zip>
```

Optional refresh integration requires an exact `--model-id`/`--expected-revision` and explicit provider configuration or `--scripted`. The browser cannot choose arbitrary filesystem paths. Browser restore creates a new server-selected world, leaving the active world intact.

Private restore packages preserve canonical events, operation receipts, failed/conflicting proposals and referenced bytes. Export refuses if any retained content is unavailable to the principal, malformed, missing its blob, or belongs to an unsupported operational audit family. Import validates the manifest, file hashes, bounded ZIP paths, exact schema and canonical custody before publishing a new directory. Public and filtered publishing are unavailable. CLI limits are 64 MiB compressed/128 MiB expanded/4,096 files; the browser accepts packages up to 5 MiB.

## Verification

Use the bounded package verifier described in [SETUP.md](../../SETUP.md). Its default smoke checks have a two-minute total budget; optional broader checks have a ten-minute total budget. Failed checks are reported before independent checks continue. Detailed UI and live-provider journeys remain separate opt-in exercises.

```powershell
python -B verify_package.py --out ../mc-check
python -B verify_package.py --out ../mc-broader-check --tests
```

The browser journey requires an existing Edge/Chromium executable and Playwright installation; optional flags select those paths. No dependency is installed automatically. Provider qualification and actual generation have separate tests; unittest discovery never calls a model. `tests/live_demo.py` requires explicit authorization for any live call; its `--recover-capture` mode only validates and replays an exact completed response. `tests/verify_live_world.py` continues a saved live synthesis through labeled synthetic correction fixtures and complete restoration without generation.

The [synthetic corpus](fixtures/README.md) contains four invented repositories and five source occurrences, including a literal copy and an intentionally unplaced JSON input. The independent finite oracle and candidate accounts do not establish exhaustive literature coverage, complete MC-SPEC conformance or user semantic acceptance. M2 learning and general M3/M4 comparison/publication remain deferred.
