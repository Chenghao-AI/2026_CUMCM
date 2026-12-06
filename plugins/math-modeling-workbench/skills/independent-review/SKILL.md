---
name: independent-review
description: Independently and adversarially review a mathematical modeling solution and paper using evidence-based scoring. Use before final submission, after major revisions, or when the user asks for criticism, scoring, or award-readiness assessment.
---

# Independent Review

Review as a skeptical judge. Do not repair the paper during the first pass and do not inherit the author's confidence.

1. Read the original problem and submission requirements first.
2. Inspect the paper as submitted, then trace sampled claims to code, data, and experiments.
3. Audit the pre-modeling literature stage: verify that the search matrix, Google Scholar and independent-index attempts, bilingual queries, citation chains, source registry, saturation evidence, and explicit modeling impact are substantive. A blank or single-route search that would have missed an exact or near-exact solution is major or blocking.
4. Score each rubric dimension with cited evidence paths.
5. Classify findings as blocking, major, or minor. A blocking issue prevents release.
6. Test for omissions, unjustified assumptions, leakage, invalid validation, inconsistent numbers, unreproducible runs, misleading graphics, and citation problems.
7. Compare raw and reported behavior over the full domain. Treat a material mismatch in trend, convergence/stability, tail, turning points, regimes, conservation, or group ordering as major or blocking even when the final value or aggregate score is close; require the backward loop to have been executed.
8. Audit narrative completeness: every subproblem must connect analysis, formulation, solver, result, independent check, reliability, and the requested deliverable. Penalize decorative algorithm stacking and evidence-starved compression.
9. Audit substantive depth against the official page limit and supplied exemplars. Under a 30-page CUMCM limit, require 28--30 substantive pages from abstract through references, excluding appendices; a shorter release candidate returns to the missing-evidence audit and may not be padded. Check formula origins and intermediate derivations, solver flowchart fidelity, convergence/profile evidence, analytical figure roles, and whether the abstract nearly fills page 1 with one question-ordered paragraph per subproblem, bold labels, and bold key results.
10. Audit the paper, appendix, and support package against the active official format profile. A format, anonymity, missing-code, or support-material mismatch that may invalidate the entry is blocking.
11. Confirm the editable source is `.tex`, its PDF was generated from that source after the latest edit, the final compile has no unresolved references/citations, and every rendered page has been visually inspected. Treat DOCX-only delivery, direct-PDF-only delivery, or unrendered LaTeX as a release defect unless explicitly required by the contest.
12. Audit mathematical logic before accepting a numerical result: reconstruct the event quantifiers and set aggregation, test assignment labels versus physical cross-effects, and verify multi-resource spatial or temporal cooperation. A benchmark gap in either direction requires a registered discrepancy audit; similarity to a reference value is not validation.
13. Run the logic-semantics audit and independently sample the constraint ledger against the original statement. Recompute at least one hand-solvable or brute-force toy case and one final plan with the production evaluator; do not accept a self-authored prose declaration as evidence.
14. Confirm visual QA postdates the final PDF, the rendered-page count equals the PDF page count, every detected flowchart page was inspected, and every core program marked in the manifest is embedded in the TeX appendix.
15. Write `reviews/review-<timestamp>.md` and decide `reject`, `revise`, or `ready-with-known-limitations`.

Use [references/review-rubric.md](references/review-rubric.md). Never guarantee an award level from self-review alone.
