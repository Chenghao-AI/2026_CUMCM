# Adaptive compute policy

## Principle

Use the fastest verified route for the actual numerical kernel, not the most impressive device. More evaluations improve an answer only after the objective, constraints, evaluator, and fidelity are correct.

## Mandatory preflight

1. Complete `analysis/compute-requirements.json` after framing and literature research.
2. Run `scripts/probe_compute_resources.py <project>` immediately before planning a material run.
3. Run `scripts/plan_compute.py <project>` and resolve every memory warning.
4. Test invariants and a hand-solvable case before benchmarking performance.
5. For GPU-suitable moderate, heavy, or extreme work, compare the real evaluator on a representative slice, write the required benchmark JSON, and run `select_compute_backend.py`. Require numerical agreement and at least the speedup recorded in the plan; a generic device smoke test proves only that the environment works.

## Routing rules

- Prefer vectorized NumPy/SciPy or Numba for branch-heavy kernels, small problems, sparse routines, MILP, graph search, event simulation, and solvers whose implementation is CPU-only.
- Prefer CuPy or CUDA-enabled PyTorch for large batchable Monte Carlo, dense array kernels, differentiable fitting, neural models, and batched geometry when the representative benchmark passes.
- Avoid nested oversubscription. A multi-process search normally uses one BLAS thread per worker; one dense fit normally uses one process and several BLAS threads.
- Derive workers from both CPU count and currently available RAM. Preserve the configured RAM floor, chunk arrays, and avoid copying the full dataset into every worker.
- Generated search code must read `MMW_CPU_WORKERS`, `MMW_DEVICE`, and optional `MMW_BATCH_SIZE` rather than hard-code local resources.
- Reserve GPU memory, size batches empirically, and free intermediate arrays between stages. An out-of-memory retry must reduce the batch and be registered; it must not silently change model fidelity.

## Search efficiency

Before brute force, consider Sobol or Latin-hypercube designs, antithetic/control variates, common random numbers, feasibility filters, cached invariant geometry, coarse-to-fine grids, multistart local refinement, successive halving, surrogate screening, and adaptive sampling. These are algorithm choices, so document their bias and validation.

## Long-run and token discipline

Launch material work through `run_compute_job.py`. Write verbose stdout/stderr, traces, checkpoints, and batches to project files. Return only a concise JSON summary to the orchestrator. Reuse a result only when code, configuration, inputs, environment, and fidelity hashes still match; otherwise rerun it.

## Final evidence

Approximate search values are not reportable final answers. Re-evaluate selected candidates with the full production evaluator, record the experiment ID in `experiments/compute-plan.json`, compare against an independent route, and run `audit_compute_evidence.py --release` together with the normal model and validation gates.
