# Admission clauses for the world-state projection — 0.2.0 (frozen MVP baseline)

Version 0.2.0 (PRIDE, DEFAULT bump). Frozen 2026-09-29 as the MVP semantic contract baseline. Reopened only by an MVP failure or an uncovered representational requirement.

Spec bundle checked against: `MC-SPEC 0.4.19-draft · 141 clauses · sha256 be8b75136580 · extracted 2026-07-28 · WORKING DRAFT, VERIFIED`. The control-plane decisions of 2026-09-08 bind to MC-SPEC 0.4.20. **Prerequisite before build:** re-extract the mc-spec bundle from the 0.4.20 HTML (`python3 scripts/extract.py <0.4.20.html> assets` then `regen.py` and `binding_index.py check`) and re-check every clause number cited here. The freeze holds on the wording of the quoted sentences, not on the numbers.

Every quotation is the operative sentence, verbatim from the bundle. Status labels:

- **normative** — the spec already says this; the compiler implements it.
- **extends** — the spec says it for one construct or leaves a field unnamed; the clause widens or adds.
- **new** — no clause covers it. Enters through §16.2 (prose clause with a worked example, review, ontology last) and is declared under §14.2.

## Part 1 · Reporting

### 1.1 The finding that governs this baseline

Most of the admission policy the atlas presented as design intent is already normative. The atlas cites no spec clause. Clauses it re-derived: §1.3 (views are projections of one derived substrate), §2.2 (pure deterministic reasoner, recompute on any input change), §2.3 (asserted / derived / measured), §3.4.1.1 (contested variables), §3.4.2 (validity interval, evaluation time as input), §4.3.3 (unmodeled is neither absent nor present), §8.2.1 (unreported is not down), §8.6 and §7.2.2 (conjuncts take the worst, alternatives the best), §10.1 (dimensions never collapsed in the substrate), §10.4 (silence over assumption), §11.3 (absence eliminates only where something could have observed), §12.1 (a projection declares its narrowing).

The compiler is therefore an implementation of the spec's reasoner and projection rule, plus one new layer beneath asserted facts (primitive records and atomic assertions), plus one new construct family (reference points and sensor or control functions), plus a small number of compiler contracts that the spec does not require and that are labeled here as such.

### 1.2 The admission clauses

| # | Admission rule (plain wording) | Governing clause, quoted | Status |
|---|---|---|---|
| A1 | A primitive record enters as one asserted fact: *source S supplied record R at time t*. The content of R is not admitted as a world fact by that entry. | §2.3: "Every fact carries explicit provenance, of one of three kinds: asserted (seeded or authored), derived (reasoner-produced), or measured (established by running a test against the world, §4.4.3.1)." | **extends** — the record shape is new; the discipline that nothing else enters is §2.3 with §2.2. |
| A2 | A world claim built from a record enters only as the derived output of a versioned mapping rule over the record's atomic assertions, or as a measured fact carrying its test. A language model's extraction enters as an immutable interpretation proposal, asserted with the model as its source, never as a derived fact. | §2.2: "derived facts are a function of asserted inputs only — no clock, no randomness, no hidden state — and identical inputs MUST yield identical derived facts". §2.3: "A measured fact MUST carry the test that produced it". | **extends / compiler contract** — the spec requires deterministic derivation and provenance; it does not require every record to pass through a versioned mapping, and the model-as-source treatment is our decision. |
| A3 | Every derived claim carries the rule and rule version that produced it, the library revision, its support environments (sets of atomic assertion IDs), its validity interval, and the evaluation time. The validity interval of one conjunctive support environment is the intersection of its premises' intervals; a claim with several alternative environments is valid over the union of those intersections. The projection is recomputed on any input change; historical derivations are retained, addressable, and replayable. | §2.5: "A derived fact MUST carry the revision of the maneuver library it was derived against". §2.2: "All derived relations here MUST recompute when any input they depend on changes." §4.3.2: "recomputed, never retracted (§10.2)". §3.4.2: "Evaluation time is an input to the reasoner, not a clock it reads". | **extends** — recompute-on-change and library revision are normative; rule identifier, rule version, support environments, the union rule, and retained historical derivations are ours. |
| A4 | Absence has four readings and they never collapse: absent (unasserted inside a declared completeness scope), unmodeled (outside every scope; defaults to neither absent nor present), unreported (a source about which nothing has been said), and not observable from the evaluating reference point. A signal missing from a source that could not have seen it eliminates nothing. | §4.3.3: "Unmodeled MUST NOT default to absent or to present." §8.2.1: "unreported MUST NOT be read as not-down." §11.3: "Non-observation by an instrument that could not have seen it is not evidence of anything." | **normative** for three readings; **extends** for the fourth, which depends on N1. |
| A5 | Conflict is kept, never resolved by arrival order. Two unordered writes to one variable make it contested and satisfaction over it undetermined; a declared tiebreak is named in the completeness claim and never presented as the ordering. Among competing explanations only what every survivor shares is asserted; plausibility orders and never eliminates. | §3.4.1.1: "Concurrent writes do not supersede one another. The variable becomes contested: it carries both values, satisfaction over it is undetermined (§3.3), and any verdict depending on it is reported as undetermined rather than resolved." §11.4: "A conformant implementation MUST assert as fact only what is forced." §11.2: "It MAY order the fan; it MUST NOT eliminate any member." | **normative** — alternative support environments per claim are the data model that implements the fan; they add no rule. |
| A6 | Support environments, not a scalar status. A derived claim carries one or more support environments. A conjunctive environment requires every member; an alternative set survives if any complete environment survives. Each status dimension (source availability, source trust, freshness, conflict, observability, validation) aggregates on its own: conjuncts take that dimension's worst, alternatives its best, and no dimension is collapsed into another in the substrate. Which aggregation applies is a structural fact of the support relation, not a policy choice. | Precedent, not governance: §7.2.2: "alternatives take the best, conjuncts take the worst, and which applies is a fact about the grounding rather than a policy choice." Discipline inherited: §10.1: "the record MUST NOT be collapsed in the substrate". §8.2.1: "They are orthogonal — a source can be up and untrusted". | **new** — the precedent covers grounding and robustness only; per-dimension aggregation over arbitrary world claims has no clause. Spine content under §14 (health schema); §16.2 path. |
| A7 | An expected outcome is derived from the posture and the rules. An observed outcome is measured and carries its test. The measured value governs the observed-outcome field. A match is confirmatory evidence for the model under that test. A mismatch marks a diagnostic frontier over the premise records, the policy interpretation, the transition rule, execution fidelity, unmodeled conditions, and the outcome observation itself; it does not by itself make any premise false. Both values are carried and the disagreement is a finding. What observation would discriminate is a separate derived output. | Precedent: §4.4.3.1.2: "the measured verdict governs and the estimate MUST be recomputed rather than averaged with it." §7.2.1: "Where the two disagree the disagreement MUST be flagged and both values carried; the disagreement is a finding, not a defect." §11.2.2: "diagnostic selection names what would eliminate, and eliminates nothing by itself." | **normative** precedent for measured-over-derived and disagreement-as-finding; **extends** for control outcomes (block or allow) and the diagnostic frontier over a transition. |
| A8a | A target view reads derived facts only and adds no reasoning. Every narrowing and every reordering is declared. A verdict over the record is a named projection with its rule stated; a target that declares no projection has no verdict. | §12.1: "A projection MUST NOT introduce new reasoning: if a view needs a fact the substrate does not derive, the substrate is extended (through this spec), not the view." §10.1.2: "A projection reading the record MUST be named and its rule stated". §10.1.3: "a deployment that declares nothing has no verdict, not this one." | **normative**. |
| A8b | A target profile declares its mandatory qualifiers. Where a target cannot carry a mandatory qualifier of a claim it would render, emission is refused for that claim and the refusal is itself an output with its cause. Declared narrowing under A8a does not license dropping a mandatory qualifier. | None. The spec permits any declared narrowing; it does not rank qualifiers as mandatory. | **new** — target-contract requirement. |

### 1.3 The two new constructs, frozen

Both are **new**, enter through §16.2 ("New concepts enter MC in order: (1) prose definition plus a worked schematic example, as a draft clause here; (2) external review of the clause; (3) formalization into the ontology, last."), and are declared under §14.2 in the completeness claim of every target they apply to.

**N1 · Reference point.** Any entity in information flow: agent, sensor, host, identity. For reference point r at evaluation time τ, four relations kept separate:

- could-observe: the upper bound, derived from typed relations by the visibility rule pack;
- actually-observed: a subset of could-observe, established by record or testimony;
- derivable: the closure of actually-observed under the rules available to r (shared rules by default; a custom reasoning profile is recorded per reference point and paid for only when used);
- believed: a separate relation with its own support; neither contains nor is contained in derivable.

Typed relations: supplied (source → record), canAccess, exposes, couldObserve, observedBy. mc-core carries signatures and domain/range only. Composition rules live in `mc-rules-visibility`, a separate versioned package recompilable against the same history; they do not join the rules shipped beside mc-core.

**N2 · Sensor or control function.** A control or sensor carries functions. Each function declares: observe, evaluate or enforce; entity types; attributes exposed; configuration required per attribute; P, m or Q elements it can supply evidence about; transition capability (observe-only or can prevent, permit, modify, terminate); runtime state; governing policy; support; valid interval. Reliability, visibility and enforcement are carried per function.

Altitude rule: a function capability template is type altitude; a deployed and configured function instance at (entity, τ) is occurrence altitude and needs posture evidence. §10.1: "a record MUST name the posture (§4.3.2) and the evaluation time (§10.2.1) it was computed against". Type-level bindings never imply deployment on a particular entity; lazy expansion consumes posture evidence.

Existing anchors: §8.1 (a face declares its telemetry sources), §8.4.2 (shared collection must be declared), §8.2.2 (availability and trust are separate), §8.2.3 (a source going down carries attribution), §9.1 and §9.3 (locus × function), §10.5.2 (the record must not exceed the profile).

**§7.1.2 amendment required by N2** (narrowing, not deletion). Current text: "It cannot distinguish the signal does not exist from the signal exists and nothing collects it. This is a declared limit, not an oversight, and it MUST be carried in the completeness claim". Amendment: *Where function-scoped observability is declared, manifestation and collection MAY be represented separately. Where it is not declared, the merged-observable limitation remains and MUST be carried in the completeness claim.*

### 1.4 Rulings closed

| Ruling | Decision |
|---|---|
| Log-entry unit | Artifact → immutable record envelope → atomic assertions. The envelope retains source custody, raw artifact reference, timestamps, and parser or extractor identity. Support environments point at atomic assertion IDs. RDF may serialize assertions; it does not define the granularity. For language-model extraction: source record → immutable interpretation proposal carrying model, version, prompt, and extraction contract, with each proposed assertion independently addressable. |
| A6 generalization | New clause (1.2, A6). No universal scalar epistemic status. |
| Visibility rules | Separate versioned package `mc-rules-visibility`. Not appended to the rules beside mc-core. |
| §7.1.2 | Narrowed as in 1.3, not deleted. |

### 1.5 MVP fixtures and acceptance tests

Two fixtures, in order.

**Fixture 1 · S17.** Primitive records and atomic assertions for the four evidence sources; the repository audit and the identity mapping modeled as sensor functions with attribute-level exposure; support environments; the mapping correction as an appended entry; dependency propagation; defender and developer views derived from reference points; one missing-attribute case (function present, required attribute not exposed). Oracle for acceptance test 1: the per-step statuses the atlas's `computeLab` hard-codes for E1–E4, C1–C4, O1–O4 across its five steps; the engine must reproduce them from rules before the missing-attribute case is added.

**Fixture 2 · Malicious macro.** Function-level P/m/Q coverage; policy evaluation; enforcement capability; Expected(Block | Allow) derived from posture and policy semantics; Observed(Q) measured from a scenario run; mismatch diagnosis over the A7 frontier. The allow branch is a valid expected result where policy permits signed internal macros.

Four acceptance tests, both fixtures:

1. No hand-coded final statuses.
2. Incremental update equals clean full recompilation.
3. Historical prefix replay reproduces the earlier projection.
4. Every derived result exposes its complete support environments and rule with version.

Deferred until both fixtures pass: full 0.5 namespace migration; generalized attacker-belief modeling; per-reference-point rule engines beyond the recorded profile pointer; additional output languages; broader ontology expansion.

## Part 2 · Machine-level

```yaml
admission_clauses:
  version: 0.2.0
  state: frozen-mvp-baseline
  spec_bundle: "MC-SPEC 0.4.19-draft sha256 be8b75136580"
  recheck_against: "MC-SPEC 0.4.20"
  prerequisite: "re-extract bundle from 0.4.20 HTML; re-check every cited clause number"
  clauses:
    - {id: A1, governs: [primitive-record], cites: ["2.3","2.2"], status: extends}
    - {id: A2, governs: [interpretation, measured-fact, llm-extraction], cites: ["2.2","2.3","4.4.3.1.1"], status: extends, note: compiler-contract}
    - {id: A3, governs: [derived-claim-provenance], cites: ["2.5","2.2","4.3.2","3.4.2"], status: extends,
       new_fields: [rule_id, rule_version, support_environments], interval_rule: "conjunctive=intersection; alternatives=union of intersections", history: retained-addressable-replayable}
    - {id: A4, governs: [absence], cites: ["4.3.3","8.2.1","11.3","10.4"], status: normative, extends_for: [not-observable-from-reference-point], depends_on: [N1]}
    - {id: A5, governs: [conflict], cites: ["3.4.1.1","11.4","11.2"], status: normative}
    - {id: A6, governs: [support-environments, per-dimension-aggregation], precedent: ["7.2.2","8.6"], discipline: ["10.1","8.2.1"], status: new, path: "16.2", spine: true}
    - {id: A7, governs: [expected-vs-observed], cites: ["4.4.3.1.2","7.2.1","11.2.2","8.8"], status: normative, extends_for: [control-outcomes, diagnostic-frontier-over-transition]}
    - {id: A8a, governs: [target-emission], cites: ["12.1","10.1.2","10.1.3"], status: normative}
    - {id: A8b, governs: [mandatory-qualifiers, refusal], cites: [], status: new}
  new_constructs:
    - id: N1
      name: reference-point
      path: "16.2"
      extension_under: "14.2"
      relations: [supplied, canAccess, exposes, couldObserve, observedBy]
      states: [could-observe, actually-observed, derivable, believed]
      derivable_rule: "closure under rules available to r; default shared; custom profile recorded per r"
      rule_home: mc-rules-visibility
      ontology_home: signatures-and-domain-range-only
    - id: N2
      name: sensor-control-function
      path: "16.2"
      extension_under: "14.2"
      amends: {clause: "7.1.2", mode: narrow}
      anchors: ["8.1","8.4.2","8.2.2","8.2.3","9.1","9.3","10.5.2","10.1"]
      per_function_fields: [observe_evaluate_enforce, entity_types, attributes_exposed, configuration_required_per_attribute, pmq_elements, transition_capability, runtime_state, governing_policy, support, valid_interval]
      altitude_rule: "template = type altitude; deployed instance at (entity, tau) = occurrence altitude; needs posture evidence"
  rulings_closed:
    log_entry_unit: "artifact -> immutable record envelope -> atomic assertions; llm: source record -> immutable interpretation proposal"
    a6: new-clause-no-scalar-status
    visibility_rules: separate-package
    clause_7_1_2: narrow-not-delete
  fixtures:
    - {id: S17, oracle: "atlas computeLab statuses per step", adds: [missing-attribute-case, function-scoped-sources, reference-point-views]}
    - {id: macro, adds: [pmq-coverage-per-function, policy-evaluation, enforcement, expected-outcome, measured-outcome, mismatch-diagnosis]}
  acceptance_tests:
    - no-hand-coded-final-statuses
    - incremental-equals-full-recompilation
    - prefix-replay-reproduces-projection
    - every-derived-result-exposes-support-and-rule-version
  deferred: [0.5-namespace-migration, attacker-belief-modeling, per-reference-point-rule-engines, additional-output-languages, ontology-expansion]
```

## Change log

- 0.2.0 — frozen as MVP baseline. A2 relabeled extends (compiler contract). A3: union rule for alternative environments; "never retracted" replaced by recomputed projection with retained history. A6 rewritten as a new support-environment clause with per-dimension aggregation; no scalar status. A7: control-outcome application marked extends; mismatch is a diagnostic frontier. A8 split into A8a (normative) and A8b (new: mandatory qualifiers and refusal). Four rulings closed. Fixtures, acceptance tests, deferrals and the 0.4.20 prerequisite recorded. DEFAULT bump: label corrections and a milestone, nothing to be proud of yet; the PROUD bump waits on the fixtures passing.
- 0.1.0 — first draft. Eight clauses, two new constructs, four open rulings.
