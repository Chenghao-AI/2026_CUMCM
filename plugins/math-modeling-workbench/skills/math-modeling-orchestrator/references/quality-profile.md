# Competition quality profile

## Purpose

Quality comes from a complete argument and evidence chain, not from piling up algorithms or filling pages. The orchestrator must set a profile from the actual contest rules and problem complexity.

Before the first main-route decision, complete a broad-to-narrow literature search. Exact/near-exact solutions, related experiments, governing mechanisms, algorithms, parameter/data/standards, and known validation failures must each be covered or explicitly recorded as a gap. Search in both Chinese and English, use Google Scholar plus independent scholarly indexes or primary sources, follow citation chains, and state how the evidence changes the modeling plan. Source count alone is not a quality measure; verified diversity, saturation, and decision impact are.

## Required evidence architecture

For every substantive subproblem, require:

1. a short analysis of the mechanism, decision logic, or information structure;
2. a mathematical formulation with symbols, units, assumptions, objective, and constraints;
3. a transparent baseline;
4. a main solution algorithm with initialization, stopping rule, convergence/feasibility evidence, and computational cost;
5. an independent method or a check with materially different error sources when feasible;
6. quantitative results in a table or figure, followed by interpretation;
7. uncertainty, reliability, sensitivity, or error propagation suitable to the task;
8. failure conditions and a precise final answer to the original request.

Before model selection, also require a structural-fidelity ledger: quantify visible data fingerprints, show full-domain observed/fitted/residual diagnostics, stress-test loss weighting, and use mechanism-ordered ablations. An optimizer may converge while the model remains invalid.

Apply this as a stage gate, not an optional visualization. A correct endpoint with a wrong whole-domain path fails. Any central mismatch in trend, convergence/stability, plateau/tail, turning points, regimes, conservation, or cross-group ordering must reopen the earliest responsible stage and follow the data/preprocessing -> assumptions/boundaries -> mechanism/model -> objective/constraints -> solver diagnostic loop.

Do not force two algorithms when the second would be fake duplication. In that case use a theoretical identity, synthetic recovery, conservation law, solver certificate, external benchmark, expert check, or independently coded implementation.

When a benchmark or exact/near-exact solution exists, add a discrepancy budget covering data, mathematical model, parameter evidence, objective/statistics, solver, and validation. A large numerical difference is a modeling gate, not a formatting footnote. Preserve the benchmark answer as quarantined evidence until reproduced.

Treat solver evidence and uncertainty labels as release artifacts. Save traces/profiles and stopping/feasibility status; distinguish confidence, resampling, solver, sensitivity, scenario, cross-method, and external-accuracy ranges.

## Paper-depth heuristic

- Do not optimize for the shortest report.
- When the official body limit is 30 pages, plan 28--30 substantive pages from abstract through references, independent of the number of subproblems. A draft below 28 pages returns to a missing-evidence review; the official maximum remains a hard limit and padding is forbidden.
- Allocate pages by evidence needs. A full derivation, algorithm, numerical result, and validation loop is more valuable than decorative background.
- Require a first page that answers each question with exact model-conditional results and decisive validation, a solver flowchart when the computation is multi-stage, and distinct analytical figures for raw structure, fit, convergence/profile, sensitivity/ablation, and full-domain behavior as applicable.
- Keep the abstract to one page when required and move complete code and large intermediate outputs to appendices/supporting materials.

## Exemplars

When a user supplies an exemplary paper, extract transferable patterns: narrative structure, evidence density, model-algorithm pairing, validation design, figure/table roles, and appendix organization. Also record its central values with exact locations and compare them after current runs. Treat its mathematics and conclusions as claims to be verified, not as ground truth; never tune simply to resemble its answer.
