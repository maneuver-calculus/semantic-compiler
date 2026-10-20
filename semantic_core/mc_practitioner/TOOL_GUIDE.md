# MC assistance for a reasoning trial

This tool computes support relationships among your source-cited interpretation proposals using the accepted MC core. It does not extract the report for you, judge entailment, choose the action plan, certify applicability, or authorize execution. All interpretations remain provisional. A real quotation attached to an unrelated assertion can still produce provisional support; you must check passage meaning yourself. Independent evaluation grades that meaning and the resulting action quality.

Read `packet/task.md`, the mission, the report, ORION records and catalog. `packet/source-records.jsonl` mechanically indexes the same permitted text with stable IDs. Create a proposal JSON containing:

```json
{
  "schema_version": "mc-practitioner.proposal.v1",
  "producer": {
    "model": "COPY requested model from runtime-config.json",
    "effort": "COPY requested effort",
    "model_version": "UNOBSERVED",
    "prompt": "Your actual extraction/comparison instruction or exact reference to your saved instruction"
  },
  "extractions": [
    {"id": "your-unique-claim", "source_id": "an ID from source-records.jsonl", "quote": "an exact substring of that record's content", "subject": "your named subject", "predicate": "your scoped property", "value": "your interpretation"}
  ],
  "queries": [
    {"id": "your-query", "subject": "your named subject", "predicate": "your scoped property", "expected": "your interpretation"}
  ],
  "assessments": [
    {"id": "your-conjunction", "premises": ["your-query"]}
  ]
}
```

Choose subjects/properties to preserve scope: a report behavior is not an ORION occurrence; a hypothetical lab configuration is not production state; a catalog proposal is not a validated or authorized capability. Queries can include missing selectors to expose prerequisites without fabricating an assertion. `expected` is optional; if supplied, it is a model-selected query target, not an evaluator answer. Competing same-selector interpretations remain unordered and can conflict. Assessments conjoin named query support with a provisional validation cap. There is no automatic semantic entailment checker.

Using the supplied Python interpreter, with `PYTHONPATH` set to the exported runtime directory:

```
python -B -m mc_practitioner assist --packet packet --proposal proposal.json --output mc-call-001
```

Every call needs a new output directory. The tool returns the qualified summary and saves the complete proposal, raw cited sources, native append-only history, world, support environments, receipts, snapshot and timing. Read the result before completing your action plan, cite it where useful, and resolve or retain its limitations honestly. The raw receipt establishes a computation, not the truth of an interpretation. Execution, effect, visibility and detection remain unmeasured unless the actual source independently supports the appropriate claim.

The tool uses recorded logical time 0 and timeless proposal scope, preserving source dates in source text. This treatment does not establish event chronology beyond your explicitly scoped interpretations. C1 is a fresh reconstructed-context trial with your own C0 history retained as context. New calls compute against the newly supplied effective packet; they do not silently import C0 assertions or promote them into world facts.
