"""Convert verified NumPy results to JSON matrices for template-preserving XLSX export."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def rounded(values: np.ndarray) -> list[list[float]]:
    out = np.round(np.asarray(values, dtype=float), 6)
    out[np.abs(out) < 0.5e-6] = 0.0
    return out.tolist()


def position_rows(xy: np.ndarray) -> np.ndarray:
    # Input axes are time, handle, coordinate.  Template rows are x,y for
    # handle 0, then x,y for handle 1, and columns are times.
    return np.transpose(xy, (1, 2, 0)).reshape(xy.shape[1] * 2, xy.shape[0])


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, required=True)
    args = parser.parse_args()
    project = args.project.resolve()
    q1 = np.load(project / "data/processed/q1-results.npz")
    q2 = np.load(project / "data/processed/q2-results.npz")
    q4 = np.load(project / "data/processed/q4-results.npz")
    payload = {
        "result1": {
            "position": rounded(position_rows(q1["xy"])),
            "speed": rounded(np.transpose(q1["speed"], (1, 0))),
        },
        "result2": {
            "values": rounded(np.column_stack((q2["xy"][:, 0], q2["xy"][:, 1], q2["speed"]))),
        },
        "result4": {
            "position": rounded(position_rows(q4["xy"])),
            "speed": rounded(np.transpose(q4["speed"], (1, 0))),
        },
    }
    output = project / "data/processed/workbook-payload.json"
    output.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps({k: {s: [len(v), len(v[0])] for s, v in item.items()} for k, item in payload.items()}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
