# Model development standard

## Required model card

- Purpose and linked subproblem
- Inputs, outputs, variables, parameters, and units
- Assumptions and theoretical basis
- Objective and constraints
- Estimation or solution algorithm
- Initialization, stopping rule, convergence/feasibility evidence, and computational complexity
- Complexity and numerical stability
- Baseline and alternatives
- Independent cross-check and why its error source differs
- Benchmark relationship and six-layer discrepancy status when an exemplar or near-exact solution exists
- Validation plan
- Known failure modes

## Selection criteria

Prefer the simplest route that satisfies requirements and survives validation. Compare fit/predictive performance, robustness, interpretability, data dependence, runtime, reproducibility, and usefulness of outputs.

## Model-algorithm-result chain

Each subproblem should normally contain the following chain in both the implementation and paper:

1. derive or justify the governing relation;
2. identify unknowns, observables, constraints, and nuisance terms;
3. establish identifiability or clearly limit the claim;
4. solve with a documented algorithm;
5. show convergence, feasibility, or optimality evidence;
6. compare with a baseline or independent route;
7. quantify uncertainty or sensitivity;
8. interpret the result in the original problem domain.

Before accepting this chain, list material structural fingerprints in `analysis/structural-diagnostics.md`. Require full-domain observed/fitted/residual views and a feature-specific diagnostic. Phase agreement with an incorrect envelope, mean agreement with an incorrect tail, or average accuracy with a missed regime is a model failure.

When robust losses, weights, clipping, smoothers, or nuisance trends are used, compare against an untruncated or regime-balanced predictive error and inspect which observations are suppressed. Add candidate mechanisms one at a time so a nested ablation can separate, for example, dispersion from recurrence or trend from saturation.

Save enough solver evidence to distinguish a valid optimum from a polished final number: initial values or population, bounds, objective trace or parameter profile, stopping reason, constraint violation, multistart dispersion, and runtime where applicable. Local convergence is not global validity.

If two defensible routes disagree, decompose data/model/parameter/objective/solver/validation differences and retain the disagreement in the paper. Do not silently average or select the result closest to an exemplar.

An additional algorithm is valuable only when it supplies a distinct check or solves a distinct subtask. Decorative algorithm stacking is a defect.

## Implementation rules

- Keep data preparation separate from model fitting.
- Before optimization, rewrite every verbal event as an explicit quantified predicate and set operation. For multiple resources and targets, test the order of `max`, `min`, union, intersection, and summation on a hand-checkable toy case; different orders are different models.
- Separate administrative assignment labels from physical eligibility. Unless the mechanism forbids an interaction, evaluate every active resource against every target first and use labels only for reporting or capacity accounting.
- For spatial coverage by several resources, test collective coverage directly (for example, target-point maximum after resource minimum). A union of resources that each cover the whole target is generally not equivalent to collective coverage of different target parts.
- Make randomness controllable and record seeds.
- Save configurations and results; do not rely on notebook cell state.
- Treat solver convergence and feasibility as evidence that must be checked.
- A polished equation does not substitute for a successful, registered run.
