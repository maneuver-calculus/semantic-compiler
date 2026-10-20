# SD-009 — 0.4.20.2-rc2 posture reconciliation

**Status:** implemented in 0.5.0-alpha.2.

## Decision

Rebase alpha.1 from 0.4.20.1 to recovered `mc-core 0.4.20.2-rc2` before semantic expansion.

New rc2 semantic terms are mapped as:

- `DeploymentPosture` → `mc.defense.DeploymentPosture`
- `deploysDefender` → `mc.defense.posture.deploys`

The migrated `mc.coverage.record.posture` range points to the structured `DeploymentPosture` class. The rc2 posture-related SHACL identifiers and all rc2 rules are migrated as support/executable artifacts.

## Boundary

Open rc2 posture forks not encoded in rc2 are not silently decided by this alpha beyond the operational extension's distinct `Deployment` concept.
