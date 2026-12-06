---
name: data-analysis
description: Audit, clean, explore, and document datasets for mathematical modeling. Use when a contest problem includes tabular or structured data, when derived data must be produced, or when data quality may affect conclusions.
---

# Data Analysis

Preserve `input/` unchanged. Write derived files only under `data/processed/`, plots under `figures/`, and findings to `data/data-audit.md`.

- Inventory files, schemas, units, encodings, missingness, duplicates, ranges, category cardinality, and time/order semantics.
- Detect leakage, inconsistent units, impossible values, sampling bias, and transformations that alter interpretation.
- Produce question-driven exploratory evidence before modeling: raw-data plots, transformed-domain plots, distribution/range tables, correlations or structural diagnostics, and annotated anomalies. Each plot must state which modeling decision it informs.
- Inspect the whole ordered object before local summaries. For time, space, spectrum, iteration, cumulative, distributional, or grouped data, register the observed global trend and applicable convergence, plateau, damping, tail, turning-point, regime, conservation, ordering, or variance fingerprints with numerical summaries.
- Compare every material preprocessing step against the raw fingerprint. If smoothing, normalization, clipping, imputation, aggregation, detrending, resampling, or truncation changes the direction or existence of the pattern, stop and justify or revise the transformation.
- Estimate or document measurement resolution, sampling interval, censoring, rounding, and known instrument/process error; carry material data uncertainty into validation.
- Make every cleaning operation reproducible in code; never hand-edit a derived dataset without recording it.
- Distinguish descriptive patterns from causal claims.
- Record each dataset's source, checksum when practical, transformation script, and output path.
- Treat supplied result workbooks, forms, and output templates as contractual attachments rather than raw data. Preserve originals, inspect sheets/headers/formulas/merged cells/required blank rows, generate copies only under `supporting/results/`, reopen exported files, scan for formula errors, and render each final workbook for visual verification. Cross-check every written value against the canonical experiment result and capacity/row-count rules.

Run `../../scripts/audit_dataset.py` for supported CSV/XLSX inputs, then interpret results using [references/data-audit-protocol.md](references/data-audit-protocol.md). For any ordered or structured signal, also apply [references/global-pattern-consistency.md](references/global-pattern-consistency.md); a wrong whole-domain trend blocks progression even when the final value or average metric is close.
