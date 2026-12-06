# LaTeX-first competition report standard

## Authoritative format

- The editable source of record is `paper/main.tex` (or a clearly named `.tex` file). The release report is the PDF compiled from that source.
- Use XeLaTeX with the `ctex` document class for Chinese reports. Do not route the authoritative report through DOCX or a direct PDF drawing library.
- A DOCX may be produced only when the user or contest explicitly requires it; it is then a derivative, never the source of record.
- Discover the compiler rather than assuming it is on `PATH`. On Windows check `xelatex.exe` on `PATH`, `MIKTEX_HOME`, and common per-user/system MiKTeX locations. If `latexmk` lacks Perl, fall back to two or three direct XeLaTeX passes.

## Default narrative architecture

Study exemplars only for transferable organization and prose; do not copy their topic-specific models, parameters, citations, or results. Unless current official rules require another sequence, use:

1. centered title, abstract, and keywords on page 1;
2. problem background and restatement;
3. problem analysis by subproblem;
4. model assumptions with testable consequences;
5. compact notation table;
6. model construction and solution, arranged by subproblem;
7. model tests and rationality analysis;
8. model evaluation and outlook, including final answers;
9. constants or parameter table when material;
10. references;
11. appendix with supporting-material list and complete runnable programs.

Within each substantive subproblem, preserve this reading rhythm: mechanism/theory -> mathematical formulation -> numerical algorithm -> result -> independent or differently biased check -> reliability -> direct answer. Do not separate all methods from all results when that forces the judge to search across sections.

## Typography and page architecture

- A4, official margins, continuous page numbers, anonymous content, no directory unless required.
- Use Songti-like Chinese body text and Times New Roman for Latin characters and numbers; use Heiti-like headings. Body size should normally be 10--10.5 pt with 1.25--1.35 line spacing.
- Use black text and rules. Do not use colored title bands, dashboard cards, presentation-style callouts, large decorative icons, or a separate cover page.
- Center the title and first-level headings. Keep lower headings left aligned. Avoid unconditional page breaks before ordinary sections.
- Number equations that are cited later. Put table titles above and figure captions below. Prefer `booktabs` three-line tables.
- Figures contain axes, units, legend, and necessary annotations only. Put interpretations in the prose, not in oversized figure banners.
- Judge density by rendered evidence, not page count. Under a 30-page body limit, require 28--30 substantive pages from abstract through references; below 28 pages triggers a missing-evidence audit. Every added page must earn its place through derivation, data evidence, algorithm explanation, quantitative result, validation, interpretation, or a necessary figure/table. Never enlarge line spacing, force page breaks, duplicate prose, or add irrelevant background to imitate an exemplar.
- Keep page 1 nearly full but readable. Its abstract should follow the question order and state exact requested answers, the principal model/algorithm, and decisive validation. Do not crowd detailed caveats into the first-page conclusions or use a confidence interval, sensitivity envelope, or scenario range as a substitute for the requested point answer.

## Academic language

- Prefer causal connectors such as “为刻画……”“由式（x）可知……”“进一步……”“结果表明……”“综上……”.
- Write about the problem, mechanism, method, and evidence. Keep internal workflow terms such as stage gate, evidence chain, safeguard, audit closure, and failure ticket out of the submitted paper.
- Replace those terms with academically meaningful sections: method comparison, reliability analysis, error source, reasonable interpretation, and limitation.
- State the role of every method. An algorithm name without its input, constraint, output, and reason for use is incomplete.
- Explain the source of every central equation: derive it from stated laws or assumptions, or cite a verified source for the constitutive relation. Show intermediate transformations whenever omitting them would prevent a judge from checking signs, units, coefficients, or boundary conditions.
- Report only defensible significant digits. Distinguish solver stability, resampling variation, sensitivity envelope, confidence interval, and external accuracy.

## Substantive depth and visual evidence

- Before drafting, allocate a page/evidence budget. Typical roles are: one dense abstract page; 2--3 pages of restatement/analysis; 1--2 pages of assumptions/notation; 14--18 pages of subproblem derivation, solver, results, and checks; 5--7 pages of integrated validation/ablation; and 2--3 pages of evaluation, conclusions, and references.
- For a multi-stage, iterative, or branching algorithm, include one compact flowchart that exposes the actual computational path and decision gates. It must agree with code and prose.
- Use analytical figures with different jobs rather than multiple views of the same result: raw full-domain fingerprints, observed-versus-fitted behavior, residual or bandwise error, convergence/profile, sensitivity, ablation/model comparison, and final result synthesis as applicable.
- Do not hide the hardest region. If a plot or table shows a remaining mismatch, explain its location, cause or plausible cause, effect on the answer, and whether it changes model acceptance.

## Compile-and-render gate

1. Run `compile_latex_report.py <tex-file> --output-dir <build-dir>` or equivalent direct XeLaTeX passes.
2. Fail on compilation errors, missing files, undefined references/citations after the final pass, or absent output PDF.
3. Review overfull/underfull boxes; repair any visible overflow and record any harmless residual warning.
4. Render all PDF pages to images. Inspect the first page, every page containing a figure/table/equation, section transitions, references, appendix start, and code-heavy pages.
5. Check whitespace balance, orphan headings, split tables, clipped axes, unreadable labels, font substitution, hyperlink leakage, and code overflow.
6. Confirm the PDF timestamp/hash was produced after the final TeX edit. Only the compiled and visually inspected PDF may enter release.

## Whole-domain evidence

Every central ordered output must show enough of its domain to reveal convergence, divergence, tail, plateau, turning point, regime transition, periodic drift, or group ordering. If the observed target converges while the computed series oscillates or diverges, the report must not describe the model as successful. Return to data semantics, preprocessing, assumptions, mechanisms, objective/weights, boundary conditions, and the solver, then rerun and replace all dependent figures and claims.
