from __future__ import annotations

import argparse
import json
from pathlib import Path
from drying_solver import solve_case


def main(project: Path, output: Path) -> None:
    records = []
    for problem in (3, 4):
        for latent in (False, True):
            sol = solve_case(project, problem, nodes=31, latent=latent, end_time_s=5 * 86400, stop_at_dry=True, rtol=3e-6, max_step_s=300)
            finish = sol.finish_time_s
            t, c = sol.fields(finish if finish is not None else sol.result.t[-1])
            records.append({
                "problem": problem,
                "latent": latent,
                "finish_time_s": finish,
                "finish_time_h": None if finish is None else finish / 3600,
                "temperature_c_range": [float(t.min() - 273.15), float(t.max() - 273.15)],
                "moisture_range": [float(c.min()), float(c.max())],
                "nfev": int(sol.result.nfev),
            })
    payload = {"status": "completed", "records": records}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("project", type=Path)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    main(a.project.resolve(), a.output.resolve())
