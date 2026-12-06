---
name: validation-and-sensitivity
description: Validate mathematical models with baselines, error analysis, robustness checks, sensitivity analysis, ablation, and extreme-case tests. Use before claiming model quality or after changes to data, assumptions, parameters, or code.
---

# Validation And Sensitivity

Produce `experiments/validation-report.md` and tabular results supporting every major claim.

- Select methods appropriate to the problem: holdout or cross-validation, residual analysis, out-of-sample tests, simulation recovery, conservation checks, optimality gaps, or expert-consistency checks.
- Compare against a meaningful baseline.
- Cross-check central outputs using a method with different assumptions or numerical failure modes whenever feasible; report disagreement rather than averaging it away.
- Classify the error source of every cross-check and state which dependencies remain shared. When results differ materially, decompose data, model, parameter, objective, solver, and validation differences before adjudication.
- Quantify reliability with task-appropriate statistics such as repeated estimates, standard deviation, confidence/credible intervals, bootstrap, error propagation, condition numbers, or solver bounds. State the assumptions behind the uncertainty measure.
- Name every reported range by type: confidence/credible interval, resampling variation, solver variation, parameter-sensitivity envelope, scenario range, cross-method dispersion, or externally calibrated accuracy.
- Test key parameters, high-risk assumptions, data perturbations, random seeds, and boundary conditions.
- Include dimensional analysis, order-of-magnitude checks, physical or operational plausibility, and propagation from upstream parameters to final decisions.
- Add an objective-semantics audit for every central metric: state the Boolean event, aggregation domain, quantifier order, overlap rule, and whether outputs are summed, unioned, intersected, averaged, or optimized lexicographically. Test at least one synthetic case where different choices give different answers.
- Run `../../scripts/audit_logic_semantics.py <project> --release`; validation cannot complete while a central claim lacks a completed semantics row, a traced formal constraint, a real implementation path, or registered tests.
- For multi-resource systems, include a cross-effect ablation: compare assignment-filtered evaluation with all-resource evaluation, then compare isolated-resource aggregation with true simultaneous/spatial cooperation. If the values differ, the report must use the physically justified layer and explain the internal gain without citing an exemplar in the paper.
- If a result differs materially from a supplied benchmark or exemplar, run and register the discrepancy audit even when the new result is numerically larger. Never infer impossibility from benchmark magnitude alone; require a proved bound or a common objective and constraint set.
- Include failure cases and practical limitations; do not report only successful runs.
- Add metamorphic tests appropriate to the model: relabeling symmetric agents must not change the answer; adding an eligible resource must not reduce a union/max objective; duplicating an identical set must not change a union; tightening a constraint must not improve a correctly computed maximization optimum; and direct enumeration on a small instance must match the production evaluator. Record justified exceptions.
- Evaluate the final selected parameters with the same high-fidelity evaluator used for the reported claim. Keep coarse search scores, refined scores, and final recomputation separate, and regenerate every downstream table, figure, workbook, and claim whenever the evaluator or central result changes.
- Validate accelerated and reference evaluators on deterministic toy and representative cases. GPU/CPU disagreement beyond the registered tolerance is a correctness failure, not a performance tradeoff. Recompute every reported final plan with the production-fidelity evaluator and register that experiment in `experiments/compute-plan.json`.
- Treat the compute route as evidence: report backend, environment, worker/thread counts, seeds, wall time, stopping reason, peak resource use, checkpoint recovery when exercised, and any candidates pruned by approximate screening. Run `audit_compute_evidence.py --release` before accepting a heavy-workload conclusion.
- Classify each claim as supported, partially supported, unsupported, or not testable.
- A report-blocking result must be fixed or explicitly narrow the claim before release.
- Audit solver evidence separately from model validity: require initialization/bounds, trace or profile, stopping reason, feasibility/constraint status, and multistart behavior when applicable.
- Audit structural fidelity separately from aggregate fit: full-domain overlays, residuals, envelopes/asymptotes/regimes, and the hardest contiguous holdout must support the governing mechanism.
- Issue an explicit whole-domain verdict for every central output: direction, convergence/stability, plateau/tail, turning points, regimes, conservation, and cross-group ordering as applicable. Any material reversal reopens data/modeling; it cannot be averaged away by endpoint accuracy, correlation, or low mean loss.
- Stress-test the loss function. Report regime-wise contributions and observations downweighted or clipped; a robust objective that hides a real high-amplitude regime invalidates model selection.

Use [references/validation-protocol.md](references/validation-protocol.md) for the minimum test matrix.
