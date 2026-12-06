# Mechanism fingerprint and loss-function audit

Use this protocol whenever observed data contain a visible structural fingerprint such as convergence, saturation, damping, hysteresis, asymmetry, regime change, boundary layer, tail behavior, or changing variance.

## 1. Register the fingerprint before fitting

Describe the feature numerically, not only visually. Suitable summaries include local amplitude/envelope, slope, curvature, extrema spacing, tail ratio, saturation level, autocorrelation, spectral peak, variance by regime, or conservation defect. Record the expected direction and units.

Create `analysis/structural-diagnostics.md` from the project template. Each material fingerprint must map to a governing mechanism, baseline behavior, main-model behavior, residual status, and evidence path.

## 2. Require four diagnostic views

For every central fitted curve, inspect:

1. observed data over the full relevant domain;
2. observed and fitted curves on the same axes;
3. residuals against the independent variable and fitted value;
4. a feature-specific diagnostic such as envelope, asymptote, regime-wise error, calibration curve, or residual spectrum.

A correct phase with a wrong envelope, or a good mean with a wrong tail, is a model failure rather than a cosmetic plotting issue.

The same rule applies beyond curve fitting: if the observed whole-domain result converges but the algorithm oscillates, or the observed ordering/plateau/turning behavior is reversed, immediately reopen data semantics, assumptions, model structure, objective, and solver in that order. Never accept a matching final point as compensation.

## 3. Audit the loss function

- Break the objective down by physical regime or data scale.
- Compare the chosen robust/weighted loss with at least one untruncated or scale-aware alternative.
- Check which observations receive low weight or are clipped. Confirm they are measurement anomalies rather than the mechanism being modeled.
- Do not let a nuisance trend, flexible smoother, or robust loss erase the feature that distinguishes candidate mechanisms.
- If a robust objective and ordinary predictive error rank models differently, explain the conflict and use held-out structural behavior to adjudicate.

## 4. Use mechanism-ordered ablation

Add mechanisms one at a time in causal order. Compare, for example, constant vs dynamic parameters, single-pass vs recurrent effects, homogeneous vs layered structure, or deterministic vs stochastic components. Each step must have a predicted fingerprint and a measured improvement. Do not change multiple mechanisms together and attribute the gain to one of them.

## 5. Validate the hard regime

Hold out contiguous regimes or extreme conditions, refit all parameters that would be unknown in real use, and report where identification fails. A model that only interpolates densely adjacent points has not demonstrated mechanism validity.

## 6. Separate parameter and mechanism claims

A mechanism may be strongly identified while individual material parameters remain correlated. Report profiles, multistart dispersion, boundaries, and conversion assumptions. Do not turn an effective optical parameter into an externally calibrated physical measurement without independent evidence.
