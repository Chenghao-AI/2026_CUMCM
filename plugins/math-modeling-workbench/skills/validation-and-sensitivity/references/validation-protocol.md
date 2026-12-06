# Validation protocol

Build a test matrix covering applicable lanes:

| Lane | Minimum evidence |
|---|---|
| Requirement coverage | one check per requested output |
| Baseline | comparison with a simple defensible method |
| Independent triangulation | second algorithm, analytic check, external benchmark, or independently coded route with different failure modes |
| Shared-error audit | observed feature, parameter source, data transformation, and assumptions shared by the main and check routes |
| Benchmark discrepancy | data/model/parameter/objective/solver/validation decomposition with exact benchmark locations |
| Predictive/fit quality | suitable metrics and uncertainty |
| Residual/error analysis | pattern, bias, and worst cases |
| Structural fingerprint | full-domain observed/fitted/residual views plus envelope, asymptote, tail, regime, hysteresis, or other task-specific feature |
| Global pattern consistency | explicit pass/fail for trend direction, convergence/stability, plateau/tail, turning points, regimes, conservation, and group ordering; failure triggers backward-loop diagnosis |
| Loss-function audit | untruncated or regime-balanced alternative, per-regime contributions, and list/summary of downweighted or clipped observations |
| Mechanism ablation | add mechanisms one at a time and match each gain to its predicted structural effect |
| Sensitivity | key parameters and high-risk assumptions |
| Robustness | perturbations, alternative splits, seeds, or scenarios |
| Boundary/extreme cases | expected qualitative behavior |
| Ablation | value of major components when meaningful |
| Uncertainty/error propagation | uncertainty source, propagation rule, assumptions, interval or sensitivity envelope, and interpretation |
| Solver evidence | initialization, bounds, objective/parameter trace, stopping reason, feasibility, multistart dispersion |
| Rationality | dimensions, scale, physical/operational plausibility, and consistency across subproblems |
| Reproducibility | command, environment, seed, inputs, outputs |

Do not average away a failed critical constraint. A model may have a good mean score and still be invalid.

Likewise, do not accept a correct final value when the path to it has the wrong overall behavior. Observed convergence versus predicted oscillation is a model-validity failure, not a plotting imperfection.

Each major paper claim must map to a test result. Unsupported claims are removed or narrowed.

Do not pool unlike ranges. Sampling uncertainty, block-resampling variation, parameter sensitivity, solver variation, scenario spread, cross-method disagreement, and externally calibrated accuracy answer different questions.
