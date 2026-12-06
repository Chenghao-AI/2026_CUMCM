---
name: model-development
description: Design, derive, implement, and compare mathematical models for a framed competition problem. Use after requirements and data are understood, or when revising a model after validation failures.
---

# Model Development

Work from approved requirements and assumptions. Produce derivations in `models/derivation.md`, model cards in `models/cards/`, runnable code in `models/src/`, and run configurations in `experiments/`.

- Establish a transparent baseline before introducing a complex model.
- State inputs, outputs, parameters, constraints, objective, identifiability, computational method, and expected failure conditions.
- Before coding any multi-object, multi-agent, multi-period, or multi-threat objective, write the event logic explicitly with quantifiers and set operations. Distinguish `for all` from `there exists`, union from intersection, simultaneous duration from per-object duration sum, and a reporting/assignment label from a physical exclusivity constraint. Add a small truth-table or synthetic-case test that would fail if the quantifier order were reversed.
- Treat `analysis/objective-semantics.csv` and `analysis/constraint-ledger.csv` as executable model specifications. Link every central implementation and registered test back to them; run `../../scripts/audit_logic_semantics.py <project> --release` before accepting any optimized result.
- Unless the statement or physics explicitly imposes exclusivity, evaluate every deployed resource or effect against every potentially affected object. An “intended target”, cluster, route, or task label may seed and explain optimization, but must not silently filter cross-effects in the governing model.
- Build from theory or problem mechanism to equations and only then to the numerical algorithm. Explain what each algorithm computes, why it is suitable, how it is initialized, how it stops, and how feasibility or convergence is checked.
- For each main conclusion, seek triangulation: a second algorithm, analytic approximation, synthetic recovery, external benchmark, conservation/optimality check, or independently implemented calculation that does not share the main failure mode.
- When an exact/near-exact solution, exemplar paper, or independent route differs materially from the current result, quarantine its answer and run the ten-layer discrepancy protocol before revising or defending the main value. Record all layer verdicts in `analysis/benchmark-comparison.csv` and require at least one completed controlled comparison or ablation experiment. Never tune toward the exemplar without a registered ablation.
- Treat an unexpectedly better value as seriously as an unexpectedly worse one. A trusted benchmark is an anomaly trigger, not automatically an upper bound: audit objective semantics, units, constraints, quantifier/set order, cross-effects, numerical resolution, and solver behavior before release. Record why the values are or are not comparable.
- Establish comparability before comparing magnitudes. Mark data, model, parameters, objective, constraints, units, and aggregation as same/different/unknown; never call a larger value impossible unless the reference proves an upper bound under the same specification.
- Separate physical/structural parameters from nuisance parameters and report whether fitted values are identifiable and plausible. A good curve fit alone is insufficient.
- Keep notation consistent with the report symbol table.
- Prefer complexity that improves a measured criterion; do not treat novelty as evidence of quality.
- Save solver traces, constraint violations, convergence summaries, and key intermediate outputs needed for the paper and appendix.
- Before an expensive run, complete the compute requirements, refresh `state/compute-profile.json`, and generate `experiments/compute-plan.json`. Profile and vectorize the evaluator before parallelizing it. Respect the plan's live-memory-derived worker limit and use `run_compute_job.py` so long output stays in logs and a compact machine-readable summary is produced.
- Use the GPU only for a sufficiently large, batchable kernel after a representative correctness and end-to-end timing comparison. Count host-device transfer, compilation, and batching overhead. Keep branch-heavy MILP, graph search, small scalar optimizers, and control-heavy loops on CPU unless evidence shows otherwise.
- For very large search spaces, improve sample efficiency before spending more FLOPs: low-discrepancy or stratified designs, variance reduction, feasibility pruning, coarse-to-fine search, multi-fidelity or surrogate screening, and selective high-fidelity refinement. Preserve an exact or production-fidelity evaluator for the final candidates.
- Test implementation invariants before expensive optimization: dimensions and units, boundary feasibility, zero-resource behavior, duplicate-resource idempotence where applicable, monotonicity under adding feasible resources, permutation invariance of unlabeled resources, and agreement with a brute-force or hand-solvable toy case. A converged optimizer cannot repair a wrong evaluator.
- Treat visible structural fingerprints as requirements. Quantify convergence, damping, saturation, tail behavior, regime changes, heteroscedasticity, or other shape features before fitting, and reject a model that matches a scalar metric while missing them.
- Enforce a backward loop on any global-shape failure: recheck data semantics/preprocessing, then assumptions and boundary conditions, missing mechanisms, loss/weights/constraints, and finally solver behavior. Do not continue to interpretation while observed convergence becomes predicted oscillation or any equally material trend is reversed.
- Stress-test robust and weighted losses against an untruncated or regime-balanced predictive error. Inspect which observations are downweighted so the objective cannot erase the mechanism under study.
- Add mechanisms in causal order and run nested ablations so improvements can be assigned to the correct physical component.
- Register every material run in `experiments/experiment-registry.csv`, including command, seed, configuration, outputs, and status. Register every executable source/configuration used by the command in `input_paths` or `config_path`, not only the problem data; a completed output older than any registered input is stale and must be rerun.
- If implementation evidence contradicts the chosen route, return to candidate comparison rather than hiding the failure.

Read [references/model-development-standard.md](references/model-development-standard.md) when selecting or revising a route. Read [references/benchmark-discrepancy-protocol.md](references/benchmark-discrepancy-protocol.md) whenever a benchmark or second route reports a materially different result.
Read [references/mechanism-fingerprint-and-loss-audit.md](references/mechanism-fingerprint-and-loss-audit.md) whenever data show convergence, saturation, damping, hysteresis, asymmetry, changing variance, regime transitions, or a fitted curve that is visually wrong despite a favorable objective.
Read [../math-modeling-orchestrator/references/adaptive-compute-policy.md](../math-modeling-orchestrator/references/adaptive-compute-policy.md) before launching a moderate, heavy, or extreme computation.
