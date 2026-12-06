---
name: problem-framing
description: Frame a mathematical modeling problem by extracting requirements, defining variables, auditing assumptions, decomposing subproblems, and comparing candidate approaches. Use before data processing or model implementation, or when the problem interpretation changes.
---

# Problem Framing

Produce `analysis/problem-brief.md`, `analysis/assumptions.md`, `analysis/model-candidates.md`, `analysis/solution-architecture.md`, `analysis/objective-semantics.csv`, and `analysis/constraint-ledger.csv`.

- Separate explicit requirements from inferred goals and optional enhancements.
- Map every requested output to a measurable deliverable and validation method.
- Define symbols, units, time/space scales, decision variables, constraints, and objective functions.
- Copy each consequential rule into the constraint ledger with its page/paragraph/table location, formal inequality/equality or Boolean condition, scope, boundary case, implementation path, and planned test. Do not rely on paraphrase alone for timing, capacity, ordering, exclusivity, or geometric rules.
- For every central metric, complete one objective-semantics row before selecting an optimizer: event predicate, evaluation domain, quantifier order, aggregation/overlap rule, units, label semantics, cross-effect scope, and a hand-checkable counterexample. An ambiguous interpretation that changes the answer is a user decision gate.
- Translate qualitative whole-domain behavior in the statement or attachments—such as convergence, stabilization, saturation, decay, turning, regime transition, conservation, or group ordering—into explicit model requirements and validation tolerances before choosing an algorithm.
- Classify assumptions as given, defensible simplification, empirical, or high-risk.
- Propose at least two materially different routes when possible; compare data needs, interpretability, cost, validation feasibility, and failure modes.
- For each subproblem, pre-register the complete argument loop: mechanism/decision rationale, model, main algorithm, baseline, independent check, uncertainty output, figure/table, and final answer form.
- Distinguish a model from its numerical solver. Do not present a list of algorithm names without showing which mathematical object each one estimates or optimizes.
- Extract submission-format, anonymity, appendix, code, and support-material requirements into the problem brief before modeling begins.
- Stop for user selection before committing when candidates imply materially different conclusions.

Use [references/framing-rubric.md](references/framing-rubric.md) for exit criteria.
