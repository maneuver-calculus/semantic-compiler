# External engine gate

The local package audit parses RDF/SHACL/SPARQL, compares inherited rc2 semantics, checks registry identity and regeneration, runs generalized-state/extension positive and negative fixtures, and verifies executable namespace migration.

A stamped/final release still requires execution of the complete staged MC reasoning/conformance suite in an environment with the pinned `owlrl` and `pyshacl` implementations (including the relevant advanced/SPARQL features). Those Python modules are unavailable in the current build container, so no claim is made that this engine-level gate passed here.

The release must record exact dependency versions, command line, input hashes, results and any expectation changes. A passing local structural audit is not a substitute for producer-sensitive rule and engine tests.
