# Data audit protocol

## Inventory

Record filename, format, size, sheet/table names, row/column counts, field types, units, identifiers, time fields, and provenance.

## Quality checks

- missing values and their mechanism;
- duplicates and key uniqueness;
- impossible values, outliers, discontinuities, encoding errors;
- inconsistent units or category labels;
- temporal ordering and look-ahead leakage;
- target leakage or train/test contamination;
- sample coverage and selection bias.

## Transformation record

For each transformation record input, output, script, parameters, affected rows, justification, and reversibility. Preserve raw data.

## Model-facing exploration

- Plot raw observations before smoothing or normalization.
- Inspect the complete meaningful domain before windows or local features. Register direction, convergence/divergence, saturation, damping, asymptote, tails, extrema spacing, turning points, regimes, conservation, group ordering, and variance changes when applicable.
- Quantify each material whole-domain pattern and compare it before/after preprocessing; an unexplained reversal, disappearance, or artificial creation is a data-stage blocker.
- Show transformed coordinates when the model is fitted in a transformed domain.
- Identify repeated measurements, groups, time/order structure, regimes, extrema, discontinuities, and instrument limits.
- State which features determine model choice, initialization, constraints, train/test design, or uncertainty.
- Do not use an exploratory plot as validation on the same data without acknowledging the reuse.

## Exit evidence

`data/data-audit.md` must state what was checked, what changed, remaining risks, which processed dataset the model should use, and which global fingerprints downstream models must reproduce. A local statistic or final endpoint cannot overrule a failed whole-domain check.
