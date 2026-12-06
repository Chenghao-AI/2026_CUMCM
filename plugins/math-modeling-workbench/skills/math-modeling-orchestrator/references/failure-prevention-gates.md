# Cross-problem failure-prevention gates

Use this compact incident checklist in every new end-to-end project. It generalizes failures that can survive a polished optimizer and paper.

## 1. Requirement fidelity

- Trace consequential wording to exact page/paragraph/table locations in `analysis/constraint-ledger.csv`.
- Distinguish upper bounds from required counts, intended assignments from physical exclusivity, and simultaneous events from per-object totals.
- Test equality boundaries, timing/order rules, capacity, units, coordinate conventions, and output-template semantics.

## 2. Objective and evaluator correctness

- Write the Boolean event before its numerical surrogate.
- Write quantifiers and set operators in execution order; use a tiny counterexample that changes value when `min/max`, `exists/forall`, union/intersection, or sum/common-duration is reversed.
- For multiple resources, compare assignment-filtered, all-resource isolated aggregation, and true cooperative evaluation.
- Test invariants before optimization. A solver trace validates the solver, not the evaluator.

## 3. Reference-result anomaly handling

- Quarantine reported values and first decide whether the specifications are comparable.
- Audit the ten registered layers separately: data, governing model, parameters, constraints, units, event definition, aggregation, objective, solver, and validation. A material gap requires at least one completed controlled comparison or ablation experiment.
- Investigate unexpectedly larger and smaller results symmetrically. Require a proof under the same specification before treating another value as an upper bound.
- Keep this comparison internal unless the requested paper explicitly includes a literature-comparison section.

## 4. Evidence-rich paper construction

- Derive the task count from the statement. Give every subproblem a complete analysis--model--algorithm--result--check--reliability loop.
- Under a 30-page body limit, use 28--30 substantive pages through references, never padding. Put support directory and complete core listings after references.
- Make page 1 nearly full, question ordered, and bold both each question label and its decisive numerical answer. In LaTeX math mode use `\bm{...}` or local `\boldmath`, because `\textbf{$...$}` does not reliably bold mathematical glyphs.

## 5. Rendered artifact integrity

- Draw flowchart edges through whitespace; move complex loop semantics to prose when a back edge would cross nodes.
- Compile after every dependency change, render one current image per page, inspect every flowchart and representative dense pages, then write the QA record.
- Preserve supplied workbooks, regenerate output copies from canonical results, reopen them, scan formulas, and render them.

## 6. Dependency cascade

Any change to the evaluator, constraints, selected plan, or central number invalidates downstream validation, figures, workbooks, paper values, manifest/package hashes, rendered pages, visual QA, and independent review. Regenerate the whole chain before release.
