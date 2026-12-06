# Workflow and state contract

## Stages

1. `intake`: source files copied or linked, requirements and deliverables inventoried.
2. `framing`: problem brief, official submission constraints, assumptions, symbols, subproblems, candidate routes, objective-semantics matrix, constraint ledger, and the model-algorithm-validation-paper architecture complete.
3. `literature`: `literature-search-matrix.csv` covers exact/near-exact, mechanism/experiment, method/algorithm, parameter/data/standard, and validation/failure needs with Chinese and English queries; Google Scholar plus independent indexes/primary sources, citation chains, verified candidates, screening decisions, saturation evidence, gaps, and modeling impact are registered. This stage must complete before the initial main-route decision and must reopen when modeling creates new evidence needs.
4. `data`: data audit, raw whole-domain fingerprints, before/after preprocessing comparisons, and reproducible preprocessing complete, or no-data rationale recorded.
5. `modeling`: model cards, baseline, approved main model, solver traces/profiles, differently biased check, logic/invariant tests, whole-domain behavior comparisons, compute requirements/profile/plan, representative backend benchmark when required, and high-fidelity final recomputation are implemented; material runs registered. If an exemplar or near-exact result exists, `analysis/benchmark-comparison.md` first certifies comparability and then decomposes any material disagreement.
6. `validation`: claims tested against baseline, shared-error audit, global-pattern consistency gate, correctly typed uncertainty/ranges, sensitivity/error propagation, plausibility, and failure cases. A failed central pattern returns the earliest responsible stage to `in_progress`.
7. `writing`: complete paper, claim-evidence matrix, page budget, appendix, and support manifest are produced only from approved evidence.
8. `review`: independent rubric and active format profile are scored; blockers are resolved.
9. `release`: project, report, submission, anonymity, and support-package checks pass; the user approves final delivery.

## Contest identity

- Use a year/problem label explicitly supplied by the user when available.
- Otherwise inspect the PDF title, first pages, competition name, body headings, and filename.
- Treat a year or A/B/C label as confirmed only when the evidence is unambiguous.
- Ask the user when evidence conflicts or is absent. Never infer a default year or problem letter from the workspace name.
- Store the confirmed identity in both the project path and `project-state.json`.

## State rules

- `state/project-state.json` is the machine-readable checkpoint.
- A stage may be `pending`, `in_progress`, `blocked`, or `completed`.
- Store artifact paths, blockers, and the last verified timestamp; do not store long prose in JSON.
- Record human decisions and reasons in `state/decision-log.md`.
- Never mark a stage completed because a draft exists; check its exit criteria.

## Decision gates

Ask the user before selecting among materially different main routes, adopting a meaning-changing assumption, choosing subjective weights, dropping a required output, or releasing the final paper. Present evidence and a recommendation before asking.

## Release evidence

- authoritative LaTeX source, final compiled PDF, compile log, one current rendered image per page, and post-build visual-QA evidence;
- appendix with support-file list and complete runnable code when required;
- `paper/claim-evidence-matrix.csv` with no unsupported central claim;
- `supporting/supporting-materials-manifest.csv` and built ZIP/RAR package;
- report/submission audit outputs and visual PDF QA;
- literature, logic-semantics, compute-evidence, model-evidence, report, visual-QA, and submission audit outputs; material benchmark disagreement corrected, explained by registered ablations, or reflected as a narrowed claim;
- latest independent review with no blocking findings;
- user approval recorded in the decision log.

## Recovery

On a new task, read state, validate referenced paths, inspect the latest review, then continue from the earliest incomplete or invalidated stage.
