# Nexent patterns adapted for this plugin

This workflow distills architecture from the local Nexent source without requiring its web platform or model API.

| Nexent mechanism | Workbench adaptation |
|---|---|
| NL2Agent requirement clarification | Intake and framing gates |
| Manager/managed agents | Orchestrator plus focused stage skills |
| PlanRepo | `project-state.json` and decision log |
| Context manager and compaction | Small skill entrypoints and stage-specific references |
| Skills and tools | Codex skills plus local deterministic scripts |
| Verification controller | Pre-release project and report checks |
| Evaluators and thresholds | Independent review rubric and blocking thresholds |
| Failure analysis report | Review findings routed back to responsible stages |
| Versioned agents | Git history and timestamped review artifacts |

Invariant: completion is demonstrated by artifacts and checks, not asserted in prose.

