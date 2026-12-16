> Public derivative notice: this copy removes personal ballot attribution, retains vendor-neutral capability terminology, and uses a distinct `-public.2` compiler/source profile. It is not the original upstream byte-frozen package. Historical statements below describe the parent material; parent manifest hashes and the derivation boundary are recorded in `PUBLIC_DERIVATION.json` at the runtime root.

# Source-locked MC ontology compiler

The current execution identity is `mc-ontology-core/0.3.1-public.2`, targeting
**MC-SPEC 0.4.20 + final mc-core 0.4.20.2 + mc-ontology 0.5.0-alpha.2**.
The 140 source assets are pinned to this public derivative; their parent source identity is retained separately. The source manifest digest is
`d967b1ae37e738937cfb9abfcaf0ef8e00af76e8961b9d89dcf626e4a1c4b612`.
Current behavior, verification evidence and remaining source decisions are in the
[current review handoff](../../docs/ontology/2026-10-13-source-review/README.md) and
[individual requirement map](../../docs/ontology/2026-10-13-source-review/REQUIREMENT_MAP.md).
A source registry inventory is not a completion percentage.

## Run locally

Use Python 3.12+ and the exact dependencies in
[the consumer-supplied environment](../../DEPENDENCIES.md).

```sh
python3 -m venv .venv-ontology
.venv-ontology/bin/python -m pip install --require-hashes --only-binary=:all: -r locks/ontology.lock
export PYTHONPATH="$PWD/semantic_core"
export PYTHONDONTWRITEBYTECODE=1
```

On Windows use `.venv-ontology/Scripts/python.exe` and the environment syntax in
[development setup](../../docs/DEVELOPMENT.md). Ontology execution is local;
structured admission does not call a language model or extractor.

```python
from mc_world.extraction import ScriptedExtractor
from mc_world.pipeline import WorldSession

session = WorldSession(".env.local/ontology-demo", ScriptedExtractor({}))
snapshot = session.admit_ontology(
    data, source_id="source-1", context="urn:example:world", evaluation_time=10,
    inputs={"schema_version": "mc-ontology-inputs/1", "items": items},
)
query = session.query_ontology(context="urn:example:world")
computations = query["contexts"][0]["computations"]
incident = session.project_ontology(
    {"lens": "incident", "context": "urn:example:world"},
    snapshot_id=snapshot["snapshot_id"],
)
```

`data` is Turtle or N-Triples instance content. `items` is a list of closed,
versioned computation/evidence carriers described below. Both remain in the
immutable source record. They are integration fields, not new upstream MC
concepts. Source IDs cannot be reused with different bytes or inputs. Invalid
admission retains a rejection audit without committing a partial snapshot.

## Source, inference and persistence boundaries

The source may assert ordinary instances, declared orders, observations and
explicit test evidence. It cannot author derived cores, groundings, health,
coverage, fans or verdict predicates. It cannot alter locked ontology semantics
through direct schema axioms or inferred vocabulary aliases. Ordinary external
instance `owl:sameAs` is preserved; validation counts equivalent names as one
semantic value without rewriting source evidence.

Each envelope supplies its effective state frame. Omitted `fact.context` and
an explicit annotation equal to that frame mean the same frame. Actually
different frames compile separately. Named arguments, role/entity binding,
world/context/evaluation-time separation, evidence/claim/warrant relations,
ObservationWindow declarations, generic status versus typed verdict, StateView
and operational-extension distinctions are validated by the merged contracts.
None of those declarations invents a general n-ary satisfaction, warrant or
negative-observation algorithm.

Source rules and shapes retain their behavior under the one-to-one neutral namespace renaming. Separately receipted producers
run at defined dependencies and qualify the inputs to older rules where those
rules assume all carried elements are required or expand joint placements as a
Cartesian product. State eligibility affects inference inputs, not retained
asserted facts. Receipts record scoped source events, carrier inputs, output,
implementation hashes and source clauses. They conservatively seal complete
premise scopes; they are not minimal proofs per edge.

`query_ontology` selects exact RDF N3 terms and retains the complete selected
frame's qualifications, computations, analyses and receipts. Predicate filtering
does not erase the result's semantic context. Its lexical ordering is explicitly
not chronology. `project_ontology` reads one immutable snapshot through the tool,
composite, incident or environment lens; it preserves all five coverage dimensions
and declares narrowing and presentation order. A scalar verdict is only available
when the named reference projection was explicitly requested during computation.

## Versioned producer inputs

Every item has an absolute-IRI `id` and a `kind`; unknown fields are rejected.
The validation functions in the linked modules are the exact API schemas.

| Kind | Ordinary premises and derived behavior |
| --- | --- |
| [`perturbation_test`](required_sets.py) | Named record/element, removal or replacement, observed postcondition/criterion and independently declared tested population. Measured requiredness overrides an estimate; conflicting tests remain qualified. |
| [`core_computation`](cores.py) | Measured or estimated mode, population scope, library scope and revision. Computes required P/m/Q, content identity, membership, hierarchy, support, variation, element tiers and the distinct core enablement graph. Measured singleton can be exact; estimated singleton remains a provisional record, without a distinct Core. Computed empty m/Q is reported with its consequences. |
| [`state_lifecycle`](lifecycle.py) | Finite source/order-key comparisons, exact native↔datetime pairs, observed threading events, qualifying uses, explicit consumption-history completeness and attributed source withdrawals. No ingestion-order or implicit-clock shortcut. Source withdrawal preserves history and independent support. |
| [`grounding_evidence`](grounding.py) | Observable/component relation evidence, record and explicit core/computation. Produces core-relative spanning/discriminating roles, strongest alternatives and weakest conjuncts under a supplied grade order; attested measured grade remains separate. Known incidental element tiering also supports a conditional detection-loss prediction for a changed incidental key (§7.3), without changing measured health. |
| [`health_evaluation`](health.py) | Explicit time, faces, source availability and independent trust, resource/control/dependency effects and condition observations. Produces health and observation eligibility with validation override and missing-source qualifications. |
| [`coverage_evaluation`](coverage.py) | Maneuver, posture, time, modeled cells, computed required-set/core references and exact placement evidence. Derives structural breaks, type-level profile and independent break/liveness/grounding/assurance/selectivity dimensions. Missing dimensions remain visible and escalated. |
| [`typing_evaluation`](typing.py) | Explicit library/target scopes, optional nonempty `library_revision`, state facts, role bindings and supporting coverage/attempt traces. A missing revision remains null and qualified. Derives precondition readings, reachability-aware disposition and completeness-carried exclusions before attribution. Unmodeled or contested state cannot become defended. |
| [`reconstruction`](reconstruction.py) | Finite library, explicit frame/state/role bindings, depth, end constraints, hard observations and declared five-factor scoring inputs. Regresses relevance, enumerates applicable paths, then ranks. Forced and empty-fan results retain bound, library and frame qualifications; optional diagnostics do not eliminate candidates. |
| [`design_profile`](coverage.py) | `subject_kind` (`core` or `record`), `core_computation`, and `record` only for the record route. Derives the four type-level profile components without posture, deployment, health or an occurrence CoverageRecord. A provisional/unresolved core stays qualified. |
| [`precondition_completeness`](scopes.py) | Named record and enumerated completeness `claim`, with `status: "possibly-incomplete"`. Preserves known clause answers while withholding whole-record availability; propagates the omission to applicability and bounded reconstruction. It does not assert that an unmarked P is universally complete. |
| [`scope_enumeration`](scopes.py) | A named completeness scope with an explicitly empty `members` list. This distinguishes zero members from an unstated scope without inventing an RDF member. Nonempty RDF scopes retain their explicit members. |
| [`occurrence_chain`](occurrences.py) | Named RDF occurrences, concrete state-to-pattern mappings, explicit contexts and times, and optional evidence identifying the supplier of a required state. Reports grounded compatibility separately from causally supported enabling; type enablement never establishes an actual occurrence. |

A computation ID names its request, not its derived object. Dependent carriers
use `core_computation` to resolve the output Core. The Core's identity is its
normalized triple; no `owl:sameAs` equates it with a computation or record.
Different library/scoping results retain separate JSON results instead of being
silently merged into unqualified scalar properties.

Downstream `library_basis` identifies the selected maneuver-library computation,
revision, scope and source events. A missing, unselected or conflicting basis
stays qualified. The ontology execution profile is recorded separately and is
never substituted as a maneuver-library revision.

A possibly-incomplete P can leave an earlier consumable use uncertain even when
all known clauses match. Such uncertainty does not become a definitely
nonqualifying use. Threading cannot establish effects from incomplete
applicability. Reconstruction retains paths conditional on the omitted
conditions and withholds forcedness instead of treating those paths as impossible.

Coverage's `modeled_cells` declares the grid corpus scope, not deployment closure.
Negative deployment requires an applicable `postureCompletenessClaim` with a
typed, enumerated defender-action scope. An empty deployment is legitimate when
that claim covers the candidate actions. Outside the claim, missing deployment
stays unknown; known deployed positive evidence remains usable. This supported
action-scope interpretation is explicitly named in the computation receipt.

Placement transfer stays scoped to its core, maneuver, posture and time. Its
potential membership scope is separate from an established result: prevention
and response require deployed, evidenced structural breaks; detection additionally
requires a surviving, assured, time-matched face and observable grounding.
`transfer.scope` and `transfer.result_to` attach to a derived placement statement,
not an unqualified action. Support one retains its lack-of-demonstrated-transfer
qualification.

Lifecycle threading preserves the identity of supplied state facts. Every
declared postcondition must have a supported effect. A maneuver occurrence spends
its qualifying consumable preconditions, and a separate explicit use for that
same occurrence is not counted twice. Equal-time occurrences read the same
pre-event state; an unresolved first-use order is qualified.

Occurrence composition uses all lifecycle carriers in its context, even when
an optional reference names one receipt. Its explicit native/RDF clock pairs
must agree on order. Inconsistent clocks withhold affected occurrence-time
views. Compatibility alone never creates `occurrence.enables`; explicit supplier
evidence must support the concrete state relation.

Reconstruction separates numeric ranking from §7.4 evidence risk. Optional
`evidence_assessments` rows name typed `evidence`, `observable`, and
`classification_source` IRIs, with `fabricability` (`high`, `not-high`, `unknown`)
and `robustness` (`low`, `not-low`, `unknown`). Optional `evidence_reliance` rows
name an enumerated source-record `sequence`, its `evidence` list and a `complete`
boolean. A relied-on high-fabricability or low-robustness classification flags the
chain. Missing reliance or unresolved classifications remain unknown; a complete
declared scope with no adverse classification is only
`not-flagged-under-declared-scope`. Classifications are source-attributed inputs,
not default numeric thresholds or an invented robustness crosswalk. These JSON
receipts do not change enumeration, hard-evidence pruning, ranking or forcedness.
Disjunctive trajectories of the same source sequence share its declared evidence
basis; distinct source records retain distinct sequence identities.

Enumerated completeness scopes are executable. Empty explicitly complete
libraries are usable; empty estimator populations are not given an invented
meaning. Membership-comprehension strings are not executed. The existing
`requests` operations (`required_yields`, `core_support`, `defender_reachability`,
`grounding_assessment`) remain available alongside producers.

## Replay and verification

Admission and replay support `mc-ontology-core/0.3.1-public.2`, with the complete current runtime and all 140 source assets. The pre-publication `0.1.0-public.2`, `0.2.0-public.2`, and `0.3.0-public.2` runtimes are not included; these and other older ontology identities receive an explicit unsupported-version error. Older histories require their corresponding archived packages. Current source pins and executable ontology files are unchanged. An ordinary advance preserves the selected compiler identity; no existing snapshot is rewritten.

```sh
PYTHONPATH=semantic_core PYTHONDONTWRITEBYTECODE=1 .venv-ontology/bin/python -B -m unittest discover -s semantic_core/tests -q
PYTHONPATH=semantic_core PYTHONDONTWRITEBYTECODE=1 .venv-ontology/bin/python -B -m unittest discover -s semantic_core/mc_world/tests -q
PYTHONPATH=semantic_core .venv-ontology/bin/python -B -m mc_ontology.conformance --output /tmp/new-ontology-conformance.json
```

The frozen source-vector checks deliberately allow derived fixture premises and
cannot prove a producer path. Their mismatches are preserved separately from
ordinary admission tests. Current exact-checkout results and hashes, including
failures and skipped coverage, belong to the dated verification receipt.

Remaining source boundaries are localized: comprehension language, nonunique
meaning-changing common bounds, empty-subset/empty-estimator stability,
exact validity endpoints, the absent robustness crosswalk, and declared
frame/parallel-chain silences. Missing empirical data remains unknown; no
external test execution, generalized n-ary inference or universal warrant/expiry
policy is implied. `full_ontology_verified` stays false unless the full required
behavioral gate has supporting evidence.

## Review repairs in 0.3.0

An unresolved earlier consumable use retains `qualification-unresolved` and
withholds affected current satisfaction/availability until its evidence resolves.
Known-invalid uses remain nonqualifying. Ordering, source and key aliases use
semantic identity, with incompatible orders and alias-induced cycles rejected.
Unreachable hardening remains diagnostically visible and is excluded before
attribution with its completeness reason.

Unordered contradictory condition observations preserve all rows and an unknown
condition result; future firing cannot establish earlier absence eligibility.
A conjunctive grounding requires every constituent to be keyed and established
for that face, including coverage, detection transfer and absence pruning. An
independently usable alternative remains usable. A known unreachable defeating
value qualifies a placement conflict and withholds its established break/transfer.

`core_support_basis` carries the explicitly selected computation's support and
population/library/revision/completeness provenance into grounding and transfer.
Identical Core content may have different scoped support; no global scalar is
merged from those computations. Stability retains a representative inside each
selected population. Whole-tool projections retain known, selected and missing
coverage populations at each posture/time; explicit narrowing is distinct.
