#!/usr/bin/env python3
"""Write a reproducible local compute profile for a modeling project."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from compute_resources import full_profile


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    project = args.project.resolve()
    if not project.is_dir():
        raise SystemExit(f"project directory not found: {project}")
    output = (args.output or project / "state" / "compute-profile.json").resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    profile = full_profile()
    output.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(output), "cpu": profile["cpu"], "memory": profile["memory"], "nvidia": profile["nvidia"], "selected_compute_python": profile["selected_compute_python"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
