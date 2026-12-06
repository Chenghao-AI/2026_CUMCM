# Transferable patterns from strong competition papers

These patterns describe completeness and reasoning quality. They are not a license to copy another paper's formulas, parameter choices, citations, or results.

## 1. Dense but navigable argument

- The abstract answers every subproblem with methods and numbers.
- The first page is information-dense and nearly full without overflow: use one paragraph per subproblem, bold the subproblem label and decisive numerical answer, lead with exact answers, and move detailed caveats to the reliability section.
- Problem analysis previews the exact route used later instead of repeating the statement.
- A symbol table separates known constants, fitted parameters, decision variables, and indices.
- Each subproblem receives a complete modeling and validation loop.
- A final answer table lets a judge verify requirement coverage quickly.

## 2. Model and algorithm are distinct

- The governing relation is derived or justified from the problem mechanism.
- The numerical solver is explained separately: initialization, update, constraints, stopping criterion, convergence, and runtime.
- A multi-stage solver includes a flowchart faithful to the code, not a decorative process diagram.
- Flowchart edges use clear orthogonal routes through whitespace; rendered-page inspection confirms that no line, arrowhead, or label crosses a node or text box.
- Key parameters are not treated as meaningful unless identifiable and plausible.

## 3. Triangulation

- Use a transparent or analytic route for an initial estimate or baseline.
- Use a more complete numerical model for refinement.
- Cross-check with a second method or independent evidence. Explain disagreement instead of silently averaging.

## 4. Reliability is part of the result

- Report repeated estimates, residual structure, uncertainty intervals or sensitivity envelopes, and propagated errors.
- Include boundary conditions, failure cases, and conditions under which a complex mechanism matters.
- Check dimensions and order of magnitude against theory or real-world constraints.

## 5. Figures and tables have jobs

- Data/fit plots demonstrate structure and mismatch.
- Convergence plots demonstrate that the algorithm actually solved the registered objective.
- Sensitivity plots show which assumptions control the answer.
- Full-domain, convergence/profile, residual/bandwise, and ablation figures have distinct inferential roles; the paper does not rely on a single fit plot.
- Tables summarize parameter estimates, model comparisons, statistical reliability, and final answers.

## 6. Submission is reproducible

- The appendix lists support files and includes full runnable code when required.
- References close the substantive body; appendices follow them with a support directory and complete core program listings. Appendix pages are counted separately from a near-limit body-plus-references target.
- The support package includes code, acquired data, large intermediate evidence, environment notes, and a one-command reproduction entry.
- Paper values, generated artifacts, registry entries, and support files agree.

## Anti-patterns

- stretching a weak model with extra algorithms;
- treating fit quality as physical validation;
- presenting solver convergence as proof that the model is correct;
- decorative flowcharts or plots with no inference role;
- compressing a multi-part paper until derivation, solver, or validation becomes unverifiable;
- copying an exemplar's topic-specific assumptions or unverified citations.
- discussing exemplar comparisons or award-paper values inside a final report that is meant to present only the current study.
