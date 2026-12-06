# Competition paper standard

## Suggested structure

Title, abstract, keywords, problem restatement, problem analysis, assumptions and justification, notation, subproblem-by-subproblem model construction and solution, integrated validation and sensitivity, result summary, strengths and limitations, conclusion, references, and required appendices.

Each substantive subproblem should be readable as a complete mini-paper: analysis -> theory/mechanism -> formulation -> algorithm -> result -> independent check -> reliability/uncertainty -> answer. Merge headings when the argument is short, but do not omit the evidence.

## Evidence rules

- Quantitative statements must trace to registered experiments.
- Every central claim is listed in `paper/claim-evidence-matrix.csv` and points to experiments, figures/tables, derivations, or verified sources.
- Equations define all symbols and units near first use.
- Figures and tables have unique numbers, captions, units, readable labels, and discussion in the text.
- Results distinguish observed values, estimates, predictions, and recommendations.
- When an internal second route differs materially, include the scientifically relevant model ablation and adjudication. Keep exemplar or award-paper comparisons in the internal discrepancy ledger unless the user or contest explicitly requires them; the final report should explain and validate the current study on its own terms and must never rewrite a value merely to match an exemplar.
- Label uncertainty and variability by type. A sensitivity envelope or cross-method spread must not be called a confidence interval.
- Citations support borrowed facts and methods; fabricated references are blocking.
- Every cited work appears in `sources/source-registry.csv` with verified metadata and a stable URL, DOI, or documented local source.
- Limitations describe when conclusions may fail.
- Appendix source code is complete and runnable rather than screenshots or selected fragments; the file list matches the supporting-material manifest.

## Page and visual architecture

- Plan page use before formatting. Give the modeling and solution sections most of the space.
- Do not add a directory when the contest forbids one.
- Prefer numbered equations only when referenced later. Derivations should expose the key reasoning while routine algebra can be compressed.
- Use figures for data structure, algorithm flow, fit/forecast behavior, convergence, sensitivity, or decision consequences. Use tables for parameters, model comparison, statistical reliability, and final answers.
- Every figure/table must be cited and interpreted in the surrounding text. Decorative charts and raw software screenshots are defects.
- Include solver evidence when numerical optimization is central: a trace, profile, multistart distribution, feasibility certificate, or equally informative artifact. A fitted curve alone does not prove convergence.
- For fitted curves, show the full domain and preserve diagnostically important amplitudes, tails, regimes, and asymptotes. Include residual or feature-specific evidence when an aggregate metric could hide a wrong mechanism.
- State the whole-domain consistency verdict in the result narrative. A correct endpoint with an oscillatory, divergent, reversed, or otherwise wrong trajectory must be shown as a failed model and sent back for revision, not presented as successful estimation.
- If robust weighting or clipping affects model ranking, state which regimes were downweighted and show an untruncated or regime-balanced sensitivity result.
- Avoid sparse pages caused by unconditional section page breaks. Match an exemplar's evidence density and reading rhythm, not its literal page count. Inspect every rendered page for whitespace balance, orphaned headings, split tables, clipped equations, tiny labels, and code overflow.
- Under a 30-page CUMCM body limit, a release paper must use 28--30 substantive pages from abstract through references, excluding appendices. A shorter draft returns to the missing-evidence audit for derivations, formula interpretation, intermediate results, algorithm detail, analytical figures, and validation; page inflation, repeated prose, decorative figures, and spacing tricks are forbidden.
- The authoritative editable report is LaTeX. Compile with XeLaTeX/`ctex`, then render and visually inspect every PDF page. A successfully parsed `.tex` file is not evidence that tables, equations, figures, references, and listings are visually correct.
- Follow the article rhythm of strong competition papers: title/abstract first, then background and restatement, analysis, assumptions, notation, subproblem modeling and solution, tests and rationality, evaluation and outlook, constants/parameters, references, and appendix. Copy organization and restraint, never topic-specific wording or results.
- Keep submitted prose academic. Internal artifacts may discuss gates and audits; the paper should express the same substance as model comparison, reliability analysis, error discussion, and limitations.

## Final consistency sweep

Cross-check abstract numbers, body numbers, tables, figures, parameter values, dataset versions, terminology, and conclusions. Remove placeholders, internal notes, absolute-path leaks, and unsupported claims.

Also verify page count, first-page abstract, page numbering, no prohibited front matter, anonymity, file size, appendix completeness, source-code completeness, support-package agreement, and clean-environment reproduction.

Create `paper/visual-qa.md` after rendering the final PDF. At minimum record `flowchart_pages_inspected`, `edge_crossings: 0`, `text_overlaps: 0`, and `appendix_start_page`; do not infer these from source code alone.
