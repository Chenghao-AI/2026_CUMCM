"""Conservative radial heat-and-moisture solver for CUMCM 2026 A.

The state is stored at equally spaced radial nodes including the axis and
surface.  Interior fluxes use harmonic face coefficients.  The surface is a
half control volume, so Robin heat/mass transfer enters as a physical flux.
For Q4, x=r/R(t) is a material coordinate; dry-basis moisture therefore has
no artificial compression source.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json
import math

import numpy as np
from scipy.integrate import solve_ivp
from scipy.interpolate import PchipInterpolator
from scipy.sparse import lil_matrix


@dataclass(frozen=True)
class Environment:
    time_s: np.ndarray
    temperature_c: np.ndarray
    moisture: np.ndarray

    def __post_init__(self):
        object.__setattr__(self, "_temperature", PchipInterpolator(self.time_s, self.temperature_c, extrapolate=False))
        object.__setattr__(self, "_moisture", PchipInterpolator(self.time_s, self.moisture, extrapolate=False))

    def values(self, t: float) -> tuple[float, float]:
        tc = float(self.temperature_c[-1] if t >= self.time_s[-1] else self._temperature(max(t, self.time_s[0])))
        c = float(self.moisture[-1] if t >= self.time_s[-1] else self._moisture(max(t, self.time_s[0])))
        return tc + 273.15, c


def load_inputs(project: Path) -> tuple[Environment, PchipInterpolator, dict]:
    raw_path = project / "data" / "processed" / "raw-inputs.json"
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    books = raw["workbooks"]
    env_book = next(b for b in books if len(b["sheets"][0]["values"]) >= 200 and len(b["sheets"][0]["values"][0]) >= 3)
    radius_book = next(b for b in books if 100 <= len(b["sheets"][0]["values"]) < 200 and len(b["sheets"][0]["values"][0]) == 2)
    e = np.asarray(env_book["sheets"][0]["values"][1:], dtype=float)
    r = np.asarray(radius_book["sheets"][0]["values"][1:], dtype=float)
    e = e[np.all(np.isfinite(e[:, :3]), axis=1)]
    r = r[np.all(np.isfinite(r[:, :2]), axis=1)]
    et, eu = np.unique(e[:, 0], return_index=True)
    rt, ru = np.unique(r[:, 0], return_index=True)
    environment = Environment(et, e[eu, 1], e[eu, 2])
    radius_m = r[ru, 1] / 100.0
    radius_m = np.minimum.accumulate(radius_m)
    radius = PchipInterpolator(rt, radius_m, extrapolate=False)
    meta = {
        "environment_path": env_book["path"],
        "radius_path": radius_book["path"],
        "environment_last_time_s": float(et[-1]),
        "radius_last_time_s": float(rt[-1]),
        "radius_range_m": [float(radius_m[-1]), float(radius_m[0])],
    }
    return environment, radius, meta


def properties(problem: int, c: np.ndarray, t_k: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    c_safe = np.maximum(c, 1e-8)
    if problem == 1:
        rho = np.full_like(c_safe, 820.0)
        cp = np.full_like(c_safe, 2600.0)
        k = np.full_like(c_safe, 0.36)
        d = 7e-9 * np.exp(-0.89 / c_safe)
    elif problem in (2, 3):
        rho = 650.0 + 128.0 * c_safe
        cp = 1450.0 + 2736.0 * c_safe / (c_safe + 1.0)
        k = 0.21 + 0.38 * c_safe / (c_safe + 1.0)
        d = 2.4e-3 * np.exp(-0.45 / c_safe) * np.exp(-3850.0 / np.maximum(t_k, 1.0))
    elif problem == 4:
        rho = 760.0 + 90.0 * c_safe
        cp = 1850.0 + 2150.0 * c_safe / (c_safe + 1.0)
        k = 0.12 + 0.20 * c_safe / (c_safe + 1.0)
        d = 4.2e-4 * np.exp(-0.30 / c_safe) * np.exp(-3850.0 / np.maximum(t_k, 1.0))
    else:
        raise ValueError(f"unsupported problem {problem}")
    return rho, cp, k, d


def harmonic(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return 2.0 * a * b / np.maximum(a + b, 1e-30)


def radial_divergence(u: np.ndarray, coeff: np.ndarray, radius: float, surface_flux: float) -> np.ndarray:
    """Return div(coeff grad u) using nodal axisymmetric control volumes.

    ``surface_flux`` is coeff*du/dr at r=R, positive in the outward coordinate.
    """
    n = len(u)
    dr = radius / (n - 1)
    r = np.linspace(0.0, radius, n)
    face_r = (r[:-1] + r[1:]) / 2.0
    face_coeff = harmonic(coeff[:-1], coeff[1:])
    face_flux = face_coeff * np.diff(u) / dr
    out = np.empty_like(u)
    out[0] = 4.0 * face_flux[0] / dr
    denom = 0.5 * (np.square(r[1:-1] + dr / 2.0) - np.square(r[1:-1] - dr / 2.0))
    out[1:-1] = (face_r[1:] * face_flux[1:] - face_r[:-1] * face_flux[:-1]) / denom
    surface_denom = 0.5 * (radius**2 - face_r[-1] ** 2)
    out[-1] = (radius * surface_flux - face_r[-1] * face_flux[-1]) / surface_denom
    return out


def latent_heat_j_kg(t_surface_k: float) -> float:
    """Linear approximation to IAPWS saturation enthalpy difference near 0--100 C."""
    return float(np.clip(2.5008e6 - 2360.0 * (t_surface_k - 273.15), 2.2e6, 2.55e6))


@dataclass
class Solution:
    problem: int
    nodes: int
    moving: bool
    latent: bool
    result: object
    radius_function: object

    @property
    def finish_time_s(self) -> float | None:
        if len(self.result.t_events) and len(self.result.t_events[0]):
            return float(self.result.t_events[0][0])
        return None

    def fields(self, times_s: np.ndarray | float) -> tuple[np.ndarray, np.ndarray]:
        times = np.atleast_1d(times_s).astype(float)
        y = self.result.sol(times)
        return y[: self.nodes].T, y[self.nodes :].T

    def radii(self, times_s: np.ndarray | float) -> np.ndarray:
        times = np.atleast_1d(times_s).astype(float)
        if not self.moving:
            return np.full_like(times, 0.02)
        return np.asarray([self.radius_function(min(float(t), float(self.radius_function.x[-1]))) for t in times])


def solve_case(
    project: Path,
    problem: int,
    nodes: int = 101,
    latent: bool = False,
    end_time_s: float = 4 * 86400.0,
    stop_at_dry: bool = False,
    rtol: float = 1e-6,
    max_step_s: float = 120.0,
    mass_transfer_multiplier: float = 1.0,
    moving_override: bool | None = None,
    tail_temperature_offset_c: float = 0.0,
    tail_moisture_offset: float = 0.0,
    latent_heat_multiplier: float = 1.0,
) -> Solution:
    environment, radius_fn, _ = load_inputs(project)
    h_t = 25.0
    h_m = 8e-7 * mass_transfer_multiplier
    moving = (problem == 4) if moving_override is None else moving_override
    n = nodes
    y0 = np.concatenate([np.full(n, 28.0 + 273.15), np.full(n, 2.55)])

    def radius_at(t: float) -> float:
        if not moving:
            return 0.02
        return float(radius_fn(min(max(t, float(radius_fn.x[0])), float(radius_fn.x[-1]))))

    def rhs(t: float, y: np.ndarray) -> np.ndarray:
        temp = y[:n]
        moisture = y[n:]
        rho, cp, k, d = properties(problem, moisture, temp)
        t_inf, c_inf = environment.values(t)
        if t >= environment.time_s[-1]:
            t_inf += tail_temperature_offset_c
            c_inf = max(0.0, c_inf + tail_moisture_offset)
        moisture_surface_flux = -h_m * (moisture[-1] - c_inf)
        dcdt = radial_divergence(moisture, d, radius_at(t), moisture_surface_flux)
        incoming_heat = h_t * (t_inf - temp[-1])
        if latent:
            dry_solid_density = rho[-1] / (1.0 + max(moisture[-1], 0.0))
            outward_water_flux = dry_solid_density * h_m * (moisture[-1] - c_inf)
            incoming_heat -= latent_heat_multiplier * latent_heat_j_kg(temp[-1]) * outward_water_flux
        dtdt = radial_divergence(temp, k, radius_at(t), incoming_heat) / (rho * cp)
        return np.concatenate([dtdt, dcdt])

    def dry_event(_t: float, y: np.ndarray) -> float:
        return float(np.max(y[n:]) - 0.15)

    dry_event.terminal = bool(stop_at_dry)
    dry_event.direction = -1.0
    sparsity = lil_matrix((2 * n, 2 * n), dtype=int)
    for field_row in (0, 1):
        for i in range(n):
            for j in range(max(0, i - 1), min(n, i + 2)):
                sparsity[field_row * n + i, j] = 1
                sparsity[field_row * n + i, n + j] = 1
    result = solve_ivp(
        rhs,
        (0.0, end_time_s),
        y0,
        method="BDF",
        rtol=rtol,
        atol=np.concatenate([np.full(n, 1e-7), np.full(n, 1e-9)]),
        dense_output=True,
        events=dry_event,
        max_step=max_step_s,
        jac_sparsity=sparsity.tocsr(),
    )
    if not result.success:
        raise RuntimeError(result.message)
    return Solution(problem, n, moving, latent, result, radius_fn)


def sample_physical(solution: Solution, times_s: np.ndarray, radii_m: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    temp, moisture = solution.fields(times_s)
    radii = solution.radii(times_s)
    out_t = np.full((len(times_s), len(radii_m)), np.nan)
    out_c = np.full_like(out_t, np.nan)
    for i, radius in enumerate(radii):
        physical_nodes = np.linspace(0.0, radius, solution.nodes)
        valid = radii_m <= radius + 1e-12
        out_t[i, valid] = np.interp(radii_m[valid], physical_nodes, temp[i]) - 273.15
        out_c[i, valid] = np.interp(radii_m[valid], physical_nodes, moisture[i])
    return out_t, out_c


def smoke_summary(project: Path, output: Path) -> dict:
    cases = {}
    for problem, end_s in [(1, 1800.0), (2, 10800.0), (4, 10800.0)]:
        for latent in (False, True):
            sol = solve_case(project, problem, nodes=31, latent=latent, end_time_s=end_s, max_step_s=120.0)
            t, c = sol.fields(end_s)
            key = f"q{problem}_{'latent' if latent else 'sensible'}"
            cases[key] = {
                "temperature_c_range": [float(np.min(t) - 273.15), float(np.max(t) - 273.15)],
                "moisture_range": [float(np.min(c)), float(np.max(c))],
                "function_evaluations": int(sol.result.nfev),
            }
    payload = {"status": "completed", "cases": cases}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("--smoke-output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(smoke_summary(args.project.resolve(), args.smoke_output.resolve()), ensure_ascii=False, indent=2))
