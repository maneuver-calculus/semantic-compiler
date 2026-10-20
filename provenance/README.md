# Public repository provenance

This repository starts a new public Git history from the reviewed
`maneuver-calculus 0.1.0a2` / r5 source candidate.

The candidate bundle SHA-256 is
`78e333e3a82f3474b3ba6d9ec80d07ffab5857833769ed364c59158fc9d1bf41`.
The original source-manifest SHA-256 is
`42a72bd50188145364da698a6babcb5342a26a8abee69d8cb232d7dd47cad99a`.
Exact original source inventory and change records are retained in
[r5/MANIFEST.json](r5/MANIFEST.json) and [r5/CHANGES.json](r5/CHANGES.json).

The public repository adapts documentation and project links, adds publication
screening and GitHub Actions, and records those changes in its own root
`MANIFEST.json` and `CHANGES.json`. It does not represent newly built distributions
as byte-identical to the original candidate artifacts. The distribution version
remains `0.1.0a2`, which was unpublished at preparation.

Native and ontology runtime bytes, ontology source pins, synthetic fixtures and
their semantic component identities are preserved. Earlier evidence under
`verification/` is retained as labeled historical evidence. Current CI checks
the distributions built from each Git revision.

No previous Git history, local review output, virtual environment, credential,
personal workspace catalog or private document is imported into the public
repository.

After editing tracked release source, run `python -I -B scripts/update_source_manifest.py`.
It updates only the public derivative inventories, never the preserved original
inventories or ontology/native source pins. Review and stage the resulting diff.
