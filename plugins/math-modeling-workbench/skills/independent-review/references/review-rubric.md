# Independent review rubric

Score each dimension from 0 to 5 and cite evidence:

| Dimension | Weight |
|---|---:|
| Requirement coverage and problem understanding | 15 |
| Assumptions and formulation | 10 |
| Model correctness and appropriateness | 20 |
| Data quality and reproducibility | 10 |
| Validation, robustness, and uncertainty | 15 |
| Results, interpretation, and practical usefulness | 10 |
| Innovation with justified value | 5 |
| Writing, figures, structure, and consistency | 10 |
| Citations, compliance, and integrity | 5 |

Weighted score is diagnostic, not an award prediction.

## Blocking findings

- missing required subproblem or deliverable;
- central result cannot be reproduced or conflicts across artifacts;
- invalid data leakage, infeasible solution, or failed critical constraint;
- fabricated data, results, citations, or verification;
- report generated from unverified numbers;
- submission-format or anonymity violation likely to invalidate entry.

Release requires no blocking findings, all major findings resolved or explicitly accepted by the user, deterministic validators passing, and known limitations stated.

## High-quality completeness checks

Within the weighted dimensions, explicitly inspect:

- whether every subproblem has a model-algorithm-result-validation loop;
- whether literature research began before the initial main-route decision and covered exact/near-exact work, related experiments, mechanisms, algorithms, parameter/data/standards, and validation failures with Chinese and English queries;
- whether Google Scholar was actually attempted, at least one independent scholarly index or primary-source route was used, key references received backward/forward/related-work chaining, and search saturation or access gaps were recorded;
- whether adopted sources were opened and verified and whether the synthesis materially changed or confirmed model routes, assumptions, parameter bounds, baselines, and validation rather than serving as a decorative bibliography;
- whether the paper distinguishes governing model, numerical solver, and validation method;
- whether a baseline and an independent/differently biased check exist or their absence is justified;
- whether the main and check routes have an explicit shared-error audit rather than being called independent by label alone;
- whether exact/near-exact or exemplar results are compared through data/model/parameter/objective/solver/validation layers, with exact source locations and no answer matching;
- whether solver convergence, parameter plausibility, and model validity are separate claims;
- whether solver evidence includes initialization, bounds, trace/profile, stopping reason, feasibility, and multistart behavior where applicable;
- whether uncertainty/error propagation reaches the final answer;
- whether confidence, resampling, solver, sensitivity, scenario, cross-method, and external-accuracy ranges are correctly named and not pooled;
- whether figures and tables each support an inference;
- whether external constitutive formulas are cited, problem-specific equations show enough intermediate derivation to audit signs/units/boundaries, and the algorithm description matches its flowchart and implementation;
- whether the abstract answers every subproblem with an exact model-conditional value and decisive validation, instead of substituting an interval, sensitivity envelope, or vague qualifier for the requested result;
- whether the main model reproduces visible structural fingerprints across the full domain, not only phase, averages, or selected windows;
- whether a correct endpoint or average metric is being used to conceal a wrong trajectory; observed convergence versus predicted oscillation, reversed trend, wrong plateau/tail, missing turn, or broken group ordering is at least major and blocking when central;
- whether a failed global-pattern gate actually returned the workflow through data semantics, preprocessing, assumptions, mechanisms, loss, constraints, and solver checks rather than receiving a narrative excuse;
- whether robust loss, weights, clipping, smoothing, or nuisance terms suppress the regime that distinguishes competing mechanisms;
- whether mechanisms were added one at a time and validated by the predicted change in envelope, tail, asymptote, regime, or residual structure;
- whether the abstract, final answer table, body, registry, appendix, and support package agree;
- whether official first-page, page-count, no-directory, anonymity, file-size, full-code, and support-package requirements are satisfied.
- whether, under a 30-page body limit, the paper has 28--30 substantive pages from abstract through references; below 28 pages triggers a missing-evidence audit, while padding by spacing, duplication, irrelevant background, or oversized figures is a major writing defect;
- whether page breaks, whitespace, tables, equations, and code density serve reading rather than mechanically imitating an exemplar's page count;
- whether the authoritative `.tex` compiles with XeLaTeX/`ctex`, the release PDF is newer than its source and dependencies, and rendered-page inspection covers the full document;
- whether the paper uses restrained academic article typography and prose rather than slide-like banners, colored cards, workflow jargon, or raw project-management notes;

A diagnostic score above 90 does not imply award quality if any central claim lacks evidence or if the release package violates the rules.
