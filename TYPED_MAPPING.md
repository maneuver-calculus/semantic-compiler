# Release 4 · Typed Enterprise mapping

**Research Alpha Release 4 · 0.1.3a4 · 15 December 2026**
The frozen mapping is r4-20261215-2 from 0.1.3a4. Supply a whole report or an isolated passage to an authorized agent. Start with `mc-map report instructions`. The installed tools check and replay authored decisions offline. Fresh interpretation needs an agent and no built-in remote service. See [report review](REPORTS.md), [production and restoration](PRODUCTION.md) and [frozen replay](PRODUCTION_FROZEN.md). The reference material below describes the underlying revision.

R4-E01 excludes only the send-file link on membership 13215 from evidence-sensitive use. The frozen ledger retains all 9,035 links. The 9,034 remaining links do not establish occurrence.


Release 4 ships the reviewed mapping and the code that builds, checks, selects,
reads and exports it. The source atlas remains available through MappingCorpus.
The new mc-map typed commands read a second, separately checked interpretation
of that same corpus. Nothing in the new layer asserts an incident.

## Evidence revision 0.1.3a4

This revision uses the bundled 0.5.0-alpha.2-public.2+fixtures.1 model.
It retains the four fixture corrections and all original membership identities.
The new evidence ledger records 274 multi-type placements, 1,221 flagged
placements and 318 controls. The typed view now contains 8,755 illustrations
and 9,035 links. A separate comparison identifies each deliberate change.
Use this selection's own native receipt. Source acceptance remains open.

See [R4-E01](KNOWN_LIMITATIONS.md) for the unsupported link at membership
13215. The Python distribution contains the frozen selection. The original
research archive `MC-Release-4-0.1.3a4.zip` includes the full native receipt
at `evidence/native.json.gz`. That archive and the separate mapping-only
snapshot are retained research materials. The package release supplies the
wheel and source distribution separately. To obtain a full native receipt
from the installed selection, use the compilation instructions below.
[Source acceptance](SOURCE_GOVERNANCE.md) remains separate from mapping review.

## Install and inspect

In a new Python 3.12 environment with the wheel saved in `dist/`, run

```sh
python -m pip install --no-index ./dist/maneuver_calculus-0.1.3a4-py3-none-any.whl
python -m pip check
mc-map typed summary
mc-map typed show create-paused-process
mc-map typed explain create-paused-process resume-process
mc-map typed explain create-paused-process suspend-process
mc-map typed find MoonWind
mc-map typed verify
mc-map verify-corpus
```

The standard installation needs no network or third-party imports. The source
distribution also includes this guide, regression fixtures and the offline
review generator. For a fresh static HTML and Markdown pair from the installed
selection, extract the source archive and run this from its root.

```sh
python -IB scripts/r4_snapshot.py new-snapshot
```

The HTML is a saved view of the 217 comparisons sharing a state variable
and 2,130 distinct placements. It includes 1,813 judgments relative to
0.1.2a4 and 317 earlier decisions relative to Release 3. It has search,
condition and outcome filters, a theme toggle and a Markdown download. Its figures are local
equality readings. Native verification uses the separate receipt described below.
The release kit includes the original notices. Keep the attribution and license
with exported mapping data.

## What changed

The population is Enterprise 20.1, with 619 populated and 87 empty techniques,
2,345 local definitions, 24,506 placements and 648 unplaced relationships.
A projection is a qualified local definition linked to one or more reusable
maneuver records. An illustration is a source placement approved for at least
one such record. One illustration may support multiple links.

| Measurement | Release 3 | Release 4 |
|---|---:|---:|
| Definitions with projections | 766 | 820 |
| Maneuver records | 343 | 364 |
| Illustrations | 8,225 | 8,755 |
| Placement links | 8,467 | 9,035 |
| Illustrated relationships | 7,014 | 7,420 |
| Declared requirements | 401 | 430 |
| Requirements with a potential supplier | 98 | 99 |
| Directed pairs with a contribution | 120 | 158 |
| Distinct clause witnesses | 121 | 159 |

The 21 additional records distinguish a presented request from a user's
response, a process from the identity it represents, and a service connection
from a change in authority. An explicit change to an existing session can
change its controller without establishing a new login. An association between
a local name and a shared resource has its own evidence boundary. No permission
is inferred from identifying the resource. Every earlier record remains
available. The earlier 62 projection decisions remain in the revision history.

The objective is a complete account of each independently justified result.
Save-screen establishes both image content and existence at the destination
at write completion. Creation of a paused process establishes suspension and
existence of that same instance. A completed negative status observation
establishes the negative finding and knowledge of status for that one check.
Its occurrence remains open even where a source describes conditional recovery.
An ordinary status check never establishes a negative result by itself.

Q identifies an effect, P a requirement and m an action. Indexes start at zero.
The former negative test for creating a paused process followed by suspending
it now has one witness for existence and one contradiction for suspension.
The same source provides two witnesses for resuming it. Subtract the union
of satisfied requirements once per pair. A mere unknown or a different object
leaves a requirement unresolved. An incompatible value for the same coordinate
under identical bindings contradicts the requirement. Equality is the only
test used here. Order declarations never turn present into absent.

The bundled engine's canUnlock is existential. The local comparison reproduces
that unary TYPE result separately from any binding assessment. A false result
can still have a conflict. All 364 sets of requirements are possibly incomplete.
Even when all declared requirements are satisfied, availability is undetermined,
occurrence is unassessed and no causal connection has been demonstrated.

## Check a proposed binding

The default comparison is schematic. It assumes matching objects, times and
contexts. Supply a JSON file with explicit argument maps for a local check.
The following synthetic example uses one process throughout.

```json
{
  "Q0": {"world":"W","context":"C","interval":"t","host":"H","process":"A"},
  "Q1": {"world":"W","context":"C","interval":"t","host":"H","process":"A"},
  "P0": {"world":"W","context":"C","interval":"t","host":"H","process":"A"},
  "P1": {"world":"W","context":"C","interval":"t","host":"H","process":"A"}
}
```

```sh
mc-map typed explain create-paused-process suspend-process --bindings same-process.json
```

Keep both earlier clauses on A and change both later clauses to B to see two
unresolved requirements. The type relation remains true. Mixing instances
within a single declared role is rejected. Omitted arguments and unknown units
do not establish a grounded correspondence. Use named identifiers, including
an explicit domain for permissions and a scoped object for a non-host field.
Arguments are compared exactly, without implicit unit conversion or interval
arithmetic. For variables without a specialized signature the local check
requires an explicit object, world, context and interval. Supply any additional
domain constraints needed for the proposed reading.

A scalar field observation is parameterized by property, scope, host,
observer, time, unit and precision. Use the Python function
mc_atlas.condition_readings.field_check on two exported field rows and
two explicit contexts. Only an observation can be compared with a test or
recording. Record any assumed precision or units separately. In the DarkGate
review the physical memory read and comparison name the same property. The
raw reading does not specify the comparison's unit. Dyre's two referenced
properties differ even within one relationship. The EnvyScout test lacks an
identified property. A password-protected archive or document has a different
input from a software package.

The effective-permission pattern takes subject, operation and resource
arguments in an authority domain. A role assignment, an offer or higher
relative authority alone establishes no specific permission. The authority
record requires a named component and an execution start in a comparable
context. Separate program placement from execution. A general claim about
memory gives no running recipient. The same evidentiary test applies to
actors, objects and environments. The 221 reviewed result annotations bind
roles only. They contain no asserted entities or occurrences.

The nine reviewed record and property combinations use seven role schemas.
The roles for a newly created process and its designated identity refer to
one runtime. A scoped expansion compares the same subject's prior and
resulting scope in one authority domain, on one host and within one interval.
No general ranking of subjects or domains follows. A controller change
requires the same session, service and domain. Arguments remain ungrounded
until an explicit local comparison supplies them.

## Revision 2 review

| Population | Assessed | Admitted | Retained | Withdrawn | Held |
|---|---:|---:|---:|---:|---:|
| Multiple types | 274 | 0 | 274 | 0 | 0 |
| Flagged | 1,221 | 74 | 16 | 0 | 1,131 |
| Existing controls | 179 | 0 | 177 | 2 | 0 |
| Older process-state holds | 139 | 92 | 0 | 0 | 47 |
| Total | 1,813 | 166 | 467 | 2 | 1,178 |

The flagged set joins 1,178 earlier holds with 245 placements under six
techniques. The overlap is 202. Of these 245, 150 cite 121 distinct catalog
relationships with vulnerability identifiers. Eight of the 150 illustrate
a type. An identifier alone leaves affected version, exposure, remediation
and ownership unassessed. All 74 flagged admissions come from earlier holds outside the six techniques.
The six-technique set retains 16 illustrations and leaves 229 placements on hold.

A further 139 historical row holds fell outside the flagged groups. Their
definitions allow a component to become resident in an eligible process.
Earlier screening sometimes required that process to be running. Under the
revised rule 92 support a scoped illustration and 47 stay on hold. These
cases are tagged lifecycle within the 318 controls. They change the evidence
ledger only. They supply no new maneuver records or compiler relations.

Each placement uses its original identity. Each support entry uses a record
ID. A link carries a type claim, actions, its own evidence references, actor,
object and branch constraints. The catalog reference resolves through the
placement's relationship and revision. Warrant IDs resolve in the same joined
membership. Supplementary spans pin the edition, parser, locator, block,
offsets and span hash. A checked source can remain unused. Inherited single
links carry their earlier rationale. The review does not turn unknown
participant identities into wildcards or assert an event.

TA505 at line 16444 uses separate references for the two links. Transparent
Tribe at 16451 uses one source for three claims. At 16458 the conditional
download relies on the underlying passage. At 16477 a shared catalog entry
leaves event identity open. The catalog-only opening at 16323 remains disputed.
The source describes software opening a document on two branches, including
one with a separate user launch. See 16536. Source disagreement and a
contradiction between state values are distinct findings.

The completed write review removes line 10203 for missing locality and
13216 for missing receipt of the named file. The first leaves T1074-record
without an example. It returns to hold. The three completed writes now yield
file existence at the bound destination and time. An offer, memory capture
or attempted write cannot establish that result. A running instance exists
at that instant. Existence leaves eligibility to receive a particular
component open. File access and handler compatibility are separate conditions.
The stable key select-shortcut requires invocation. Selection alone is insufficient.
A described conditional response can illustrate a type when actor, action and
result are supported. The sender's objective alone is insufficient.

Of the 132,496 ordered pairs, 98 meet all stated requirements, 59 contribute
with unresolved conditions, one contributes and contradicts, 59 contradict
without contributing and 132,279 share no variable. There are 35 new
contributions. None supplies a previously uncovered requirement. The one
removed conflict depended on treating lifecycle as eligibility.

## Revision 1 history relative to Release 3

The review covers every placement in the Release 3 actor screen and every
remaining family exclusion. Those two sets are disjoint. This is an agent
assessment of the exact catalog description, assigned definition, original
basis, applicable warrant claims and their limits. Retained passages were
inspected selectively. The review did not independently reread every publisher
document. A report-only illustration requires a supported mechanism on that
placement. A described capability can illustrate a type while the occurrence
of any particular action remains unassessed.

| Group | Reviewed | New | Revised | Withdrawn | Retained | Held |
|---|---:|---:|---:|---:|---:|---:|
| User decisions and actions | 439 | 222 | 0 | 0 | 0 | 217 |
| Identity, authority and process state | 403 | 74 | 2 | 1 | 46 | 280 |
| Services and access | 407 | 55 | 0 | 0 | 21 | 331 |
| Remaining exclusions | 366 | 16 | 0 | 0 | 0 | 350 |
| Total | 1,615 | 367 | 2 | 1 | 67 | 1,178 |

A hold records why the narrower change cannot be asserted. It neither proves
that the event did not happen nor contradicts a later requirement. Among the
holds, 112 preserve partial support and 29 preserve contextual evidence. Two
revisions specify that a new process was suspended at creation. The withdrawal
removes a creation claim based only on a reference to a new recipient.
Overall, 407 links were added and three removed. Multiple justified links
may refer to the same placement.

All 24,506 placement identities are preserved. Match on the exact technique,
map digest, definition, relationship and revision. The source hash includes
the original membership and joined warrants. Release 4 retains all 3,091
earlier review entries as previous_review. Each new review includes the
previous disposition, original line number for navigation, population, method,
rationale and references. Use the compound identity when comparing releases.
The 1,615 catalog description digests and the source editions, block hashes,
parsers and offset bounds for 1,059 warrant references across 487 editions
were checked against the local corpus. Publisher text and the local cache
are excluded from the release. Identity checks cannot validate an interpretation.

The 430 requirements refer to 320 active prerequisite variables. The origin
ledger includes two retired entries. Of 322 explanations, 93 are individual and
229 are inherited group screens. Origins depend on the declared management
scope. Among the active variables, 41 are attributed to a defender, 87 to the
platform and 192 to neither. The library has 96 composable, three contested,
61 hardening-absence and 270 ambient clauses. For 19 unmatched requirements
a different value is supplied. The remaining 312 have no output on that
variable. No deployed state or attempted transition is assumed.

## Reproduce and edit

Use fresh output folders. Export also provides a full crosswalk, unplaced
ledger, rendered view, joined memberships with warrants and export hashes.

```sh
mc-map typed export original
mc-map typed rebuild original regenerated
```

The following inputs make up the authoring contract under mc-enterprise-typed/4.

| Input | Contract |
|---|---|
| authoring.json | Record key to P, m, Q and note. Separate conditions with spaces. A condition uses role:variable or role:variable:value. Present is the default. Decisions give scope, record keys and reason. Sources pin the technique and definition digest. |
| placements.jsonl | One qualified placement per line. Preserve source_sha256, original revision and map digest. Types list approved record keys. Reviews preserve the previous decision, method, reason, population and evidence. Fields and coordinates qualify the particular link. |
| selection.json | Exact published atlas, map keys, source reference IDs, empty scope and review identities. |
| profile.json | Locked ontology profile and implementation hashes. |
| origins.json | One origin per prerequisite variable, control assumptions, reachability and audit method. |
| catalog.json | Exact Enterprise 20.1 description and revision keyed by relationship. The compiler verifies both against the atlas. |
| pair-boundaries.json | Binding restrictions for each affected file and process contribution. |

Copy the inputs to a new directory before editing. Set a distinct revision.
When changing a projection, re-evaluate each linked placement and record the
basis. Keep a warrant ID from that placement or catalog as the evidence
reference. Keep review_populations, review and previous_review as history.
Record assessment_population by source hash. Each assessment stores the prior
decision, navigation line, review scope, rationale, checked sources, decision
and integrity digests. Compute support_sha256 with typed_conditions.digest
over typed_evidence.ordered_support and prior_sha256 over the before object.
Use the claim-specific evidence subset for every field and coordinate.
Maintain the origin and pair audits. Do not edit generated views directly.
A binding with multiple record keys uses the alternatives scope. Each retained
projection needs at least one supported illustration. An authoring rebuild
produces a new, unapproved folder. It cannot silently replace the installed
selection. For a new release, independently review the result, replace the
entire data/r4 set in the source project, regenerate typed_pin.py from the
SHA-256 of integrity.json, revise the acceptance fixtures, build and reverify.

The core sources are semantic_core/mc_atlas/typed_build.py for deterministic
generation, typed.py for the verified reader, typed_conditions.py for RDF
emission and selection and condition_readings.py for local checks. Installed
data includes overlay.json, registry.json, readings.json, summary.json and
integrity.json. The pin also covers every authored input. Missing or altered
resources block display and export. MappingCorpus remains independent.

For a custom atlas use Reader().select(corpus) and Reader().illustrations(corpus)
from mc_atlas.typed. Changed map selections lose only their own support.
Shared records survive through other valid definitions. The default display,
export and receipt refer exclusively to the full pinned library. A changed
selection requires a fresh compilation.

## Verify the bundled compiler

The exact profile is
`MC-SPEC/0.4.20+mc-core/0.4.20.2+mc-ontology/0.5.0-alpha.2-public.2+fixtures.1`.
The first two components are inherited identifiers. The authoritative model
is the compiler's bundled alpha.2 source set. Its SHA-256 is
`d967b1ae37e738937cfb9abfcaf0ef8e00af76e8961b9d89dcf626e4a1c4b612`.
No independent specification replacement or new compiler rule is used.
Inspect mc_ontology/sources/alpha2/docs/STATE_MODEL.md, the term registry,
decisions SD-001 through SD-007, rules r-c4-1-establishes and
r-c4-2-canunlock and the engine's coordinates.py and typing.py.
The concept identifiers in summary.json are checked against that registry.
Role patterns and entity facts remain distinct. There is no general n-ary
satisfaction rule. Conflict reporting and explicit argument checks are local.

Receipt replay needs only the standard installation. From the extracted source
root, substitute the location of the kit's native receipt.

```sh
mc-map typed check-receipt /path/to/evidence/native.json.gz
python -IB release_tests/verify_r4.py --receipt /path/to/evidence/native.json.gz
```

Use the separate ontology environment described in DEPENDENCIES.md for a
fresh compilation. The source locks directory includes the tested dependencies.
The wheel has no implicit provider dependencies. From the source root run

```sh
python -m pip install --require-hashes -r locks/ontology.lock
python -m mc_ontology
mc-map typed compile --pilot pilot.json.gz
mc-map typed check-receipt --pilot pilot.json.gz
python -IB release_tests/check_r4_scopes.py -v
python -IB release_tests/verify_r4.py --compile fresh.json.gz
```

Supply a compatible local wheelhouse with --no-index --find-links for offline
dependency installation. The complete compilation can take tens of minutes.
The independent checker reconstructs asserted triples, clause witnesses,
record pairs, unsupplied requirements, conflicts, canonical representatives
and rule outputs. The native receipt concerns the exact typed overlay and
compiler identity. Reviewed fields, origins, placements and registry bytes
are separately protected by the selection manifest. A conforming typed input
does not establish full ontology verification. See KNOWN_LIMITATIONS.md for
the inherited profile diagnostics and historical replay limitations.

## Migration and rollback

Install 0.1.3a4 in a separate environment. The release number and the
Python alpha serial are both four. Incrementing the patch component keeps
the artifact distinct from the preserved Release 3 distribution (0.1.0a4).
The mapping schema is mc-enterprise-typed/4 and the revision is r4-20261215-2.
Preserve each selection with its own profile, manifest and native receipt.

Compare the two latest Release 4 mapping directories from the extracted
source tree. Use an unused JSON output file.

```sh
python -IB release_tests/compare_review_revision.py /path/to/0.1.2a4/mapping /path/to/0.1.3a4/mapping delta.json
```

The separate source correspondence check requires the original local corpus
and its private cache. It reads the 17,636 catalog descriptions and verifies
the 1,200 warrant references, 48 supplemental spans and two attribution blocks
for the 1,813 reviewed placements. Publisher text remains external.

```sh
python -IB release_tests/verify_review_sources.py /path/to/corpus /path/to/mapping checked.json
```

The older compare_r4.py and compare_fixture_mapping.py scripts are archival
checks for revision 1. Use them with their original artifacts and wheel.
For a full clean-source test with discovery parity across four world test
workers, run the following with an external locked Python environment.

```sh
python -IBS verify_package.py --python /path/to/venv/bin/python --out ../test-results --profile ontology --full --parallel-world --timeout-seconds 2400 --total-timeout-seconds 3600
```

To read the unchanged source view, invoke mc-map list, mc-map verify-corpus
or MappingCorpus. For rollback, switch to the preserved environment or
install the previous 0.1.2a4 wheel. No saved mapping or external evidence
requires migration.
