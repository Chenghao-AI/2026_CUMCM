# Global pattern consistency gate

Use this gate for every ordered, spatial, temporal, spectral, iterative, cumulative, distributional, or multi-group dataset. A correct endpoint or low average error is not enough when the overall behavior is wrong.

## 1. Observe the whole object first

Before filtering, smoothing, segmentation, feature extraction, or fitting, inspect the raw data over the full meaningful domain. Register applicable global fingerprints: direction of trend, convergence/divergence, saturation or plateau, damping/amplification, monotonicity, extrema spacing, turning points, asymptote, tail behavior, periodicity, regime changes, hysteresis, conservation, group ordering, and changing variance.

Quantify each material fingerprint with at least one scale-aware statistic. Examples include start/end and tail ratios, local slopes, rolling or quantile envelopes, monotonicity violations, convergence rate, plateau deviation, extrema spacing, change points, cumulative balance, or regime-wise variance. Preserve the raw view alongside every transformed view.

## 2. Prevent preprocessing from changing the story

For every material cleaning or transformation, compare the fingerprint before and after. Smoothing, normalization, clipping, imputation, resampling, aggregation, detrending, differencing, truncation, and window selection must not create, erase, reverse, or artificially strengthen the target pattern without an explicit physical/statistical justification and sensitivity check.

## 3. Compare model behavior, not only final values

For each candidate model or algorithm, compare observed and predicted global fingerprints over the full domain and by meaningful regime. A predicted sequence that oscillates when observations converge, diverges when observations stabilize, or has the wrong tail/turning structure fails the gate even if its endpoint, mean, correlation, or scalar objective is favorable.

## 4. Mandatory backward loop

When a material fingerprint is missing or reversed, stop downstream interpretation and return in this order:

1. data semantics, ordering, units, alignment, and preprocessing;
2. assumptions and boundary/initial conditions;
3. missing mechanism or wrong mathematical structure;
4. objective, weights, clipping, regularization, and constraints;
5. numerical solver, initialization, resolution, and stopping rule.

Record the failure, tested correction, and evidence. Do not fix a structural mismatch by selectively deleting the difficult region or tuning toward a reference answer.

## 5. Exit rule

The data/model stage can pass only when each registered material fingerprint is reproduced within a stated tolerance, or the associated claim is narrowed and the unresolved mismatch is disclosed. Store the decision in `analysis/structural-diagnostics.md` under `全局形态一致性门`.
