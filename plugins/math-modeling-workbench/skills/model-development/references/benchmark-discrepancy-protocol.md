# Benchmark discrepancy protocol

Use this protocol when an award paper, exact/near-exact prior solution, organizer sample, or independently implemented route reports a materially different central result.

## 1. Quarantine the benchmark answer

- Record the reported value, unit, page/table/equation location, model, data subset, parameter source, objective, and solver.
- Treat the value as a comparison target, not truth.
- Do not tune undocumented weights, filters, bounds, or stopping rules merely to reproduce it.

Before comparing magnitudes, issue a comparability verdict (`same`, `different`, or `unknown`) for data, governing model, parameters, constraints, units, event definition, aggregation/overlap rule, and objective priority. A numerical gap has no directionally valid interpretation until these fields are aligned. A larger current value is impossible only when a valid upper bound is proved under the same specification.

## 2. Build a six-layer discrepancy table

| Layer | Compare explicitly |
|---|---|
| Data | file version, sample count, units, filtering, exclusions, train/test split |
| Mathematical model | governing equations, approximations, boundary/interface conditions, nuisance terms |
| Parameter evidence | fixed vs fitted parameters, literature source, bounds, priors, units/conversions |
| Objective/statistics | residual definition, weighting, robust vs squared loss, uncertainty assumptions |
| Solver | initialization, local/global method, constraints, stopping, convergence/feasibility evidence |
| Validation | baseline, independent feature/algorithm, holdout, synthetic recovery, external truth |

Write the machine-auditable layer verdicts to `analysis/benchmark-comparison.csv` and the explanatory synthesis, if needed, to `analysis/benchmark-comparison.md`. Cite exact benchmark locations and current experiment IDs. For every benchmark, complete the ten required layers: `data`, `governing-model`, `parameters`, `constraints`, `units`, `event-definition`, `aggregation`, `objective`, `solver`, and `validation`; each layer receives `same`, `different`, or `unknown`.

## 3. Reproduce by controlled increments

Run an ablation ladder instead of changing everything together:

1. current data + current model;
2. benchmark data range/preprocessing;
3. benchmark parameter anchors;
4. benchmark objective;
5. benchmark solver/initialization;
6. full benchmark specification if sufficiently documented.

Register every material run. If the benchmark omits a setting, mark it unknown rather than guessing silently.

## 4. Require differently biased triangulation

Choose a check that changes the observed feature or failure mode, for example:

- amplitude fit vs phase/peak/order relation;
- dynamic model vs conservation or integral balance;
- numerical optimizer vs analytic bound or certificate;
- time-domain fit vs frequency-domain estimate;
- predictive model vs held-out temporal/spatial block;
- same model implemented independently.

State shared dependencies. A peak method and a full-spectrum method that use the same uncertain refractive index are not fully independent.

## 5. Adjudicate without silent averaging

- Keep the current main result when it satisfies the stated model, survives validation, and benchmark disagreement is explained within a documented sensitivity or modeling difference.
- Revise the main result when a benchmark-inspired test exposes a formula, unit, indexing, data, optimization, or identifiability defect.
- Narrow the claim when neither route is decisively supported.
- Combine estimates only with a pre-justified statistical or physical rule; never average merely because values differ.

Record the decision, rejected alternatives, residual disagreement, and risk in `state/decision-log.md`.

Keep benchmark values, paper names, and discrepancy tables in internal analysis unless the user or contest explicitly requests a literature-comparison section. The submitted paper should present the current study's own formulation, ablations, validation, and limitations without discussing exemplar performance.

## 6. Preserve interval taxonomy

Label every range as one of: sampling confidence/credible interval, resampling interval, solver/multistart variation, parameter-sensitivity envelope, scenario range, cross-method dispersion, or externally calibrated accuracy. Never present one type as another.
