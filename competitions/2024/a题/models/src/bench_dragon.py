"""Geometry and kinematics for the 2024 CUMCM problem A bench dragon.

All distances use metres, angles radians, and time seconds.  The path
coordinate increases in the direction of travel.  Public-paper answers are
deliberately absent from this module.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import asinh, atan2, cos, pi, sin, sqrt
from typing import Iterable

import numpy as np
from scipy.optimize import brentq


N_BOARDS = 223
N_HANDLES = 224
HEAD_SPACING = 2.86
BODY_SPACING = 1.65
WIDTH = 0.30
END_OVERHANG = 0.275
SPACINGS = np.r_[HEAD_SPACING, np.full(N_BOARDS - 1, BODY_SPACING)]
HALF_LENGTHS = SPACINGS / 2.0 + END_OVERHANG


def spiral_arc_primitive(theta: float, a: float) -> float:
    """Arc length primitive for r=a*theta, theta >= 0."""
    return 0.5 * a * (theta * sqrt(1.0 + theta * theta) + asinh(theta))


def spiral_xy(theta: float, a: float) -> np.ndarray:
    r = a * theta
    return np.array([r * cos(theta), r * sin(theta)], dtype=float)


def spiral_dtheta(theta: float, a: float) -> np.ndarray:
    return a * np.array([cos(theta) - theta * sin(theta), sin(theta) + theta * cos(theta)])


def unit(v: np.ndarray) -> np.ndarray:
    return v / np.linalg.norm(v)


def rot90(v: np.ndarray) -> np.ndarray:
    return np.array([-v[1], v[0]])


def theta_for_primitive(target: float, a: float, hint: float | None = None) -> float:
    if target < -1e-12:
        raise ValueError(f"negative spiral arc primitive target: {target}")
    if target <= 0:
        return 0.0
    hi = max(1.0, hint or 1.0)
    while spiral_arc_primitive(hi, a) < target:
        hi *= 1.5
    return brentq(lambda th: spiral_arc_primitive(th, a) - target, 0.0, hi, xtol=1e-13, rtol=1e-14)


class Path:
    def pos(self, q: float) -> np.ndarray:
        raise NotImplementedError

    def tangent(self, q: float) -> np.ndarray:
        raise NotImplementedError


@dataclass
class EntrySpiralPath(Path):
    """Clockwise inward motion on one continuous Archimedean spiral.

    q=0 is A=(16*pitch, 0).  Negative q continues outward beyond the
    sixteenth turn, as required by the statement that every handle center is
    on the spiral; positive q proceeds inward.
    """

    pitch: float
    turns: int = 16

    def __post_init__(self) -> None:
        self.a = self.pitch / (2.0 * pi)
        self.theta0 = 2.0 * pi * self.turns
        self.s0 = spiral_arc_primitive(self.theta0, self.a)
        self.A = spiral_xy(self.theta0, self.a)

    def theta(self, q: float) -> float:
        return theta_for_primitive(self.s0 - q, self.a, self.theta0)

    def pos(self, q: float) -> np.ndarray:
        return spiral_xy(self.theta(q), self.a)

    def tangent(self, q: float) -> np.ndarray:
        th = self.theta(q)
        return -unit(spiral_dtheta(th, self.a))

    def q_at_radius(self, radius: float) -> float:
        th = radius / self.a
        if th > self.theta0:
            raise ValueError("target radius is outside starting point")
        return self.s0 - spiral_arc_primitive(th, self.a)


@dataclass
class BiarcGeometry:
    ratio: float
    radius1: float
    radius2: float
    center1: np.ndarray
    center2: np.ndarray
    join: np.ndarray
    start1_angle: float
    start2_angle: float
    direction1: int
    direction2: int
    sweep1: float
    sweep2: float

    @property
    def length1(self) -> float:
        return self.radius1 * self.sweep1

    @property
    def length2(self) -> float:
        return self.radius2 * self.sweep2

    @property
    def length(self) -> float:
        return self.length1 + self.length2


def directed_sweep(start: float, end: float, direction: int) -> float:
    if direction == 1:
        return (end - start) % (2.0 * pi)
    return (start - end) % (2.0 * pi)


def biarc_candidates(A: np.ndarray, B: np.ndarray, tA: np.ndarray, tB: np.ndarray, ratio: float) -> list[BiarcGeometry]:
    """Enumerate externally tangent two-circle S-biarcs with R1/R2=ratio."""
    out: list[BiarcGeometry] = []
    nA, nB = rot90(tA), rot90(tB)
    c = B - A
    for sign1 in (-1.0, 1.0):
        for sign2 in (-1.0, 1.0):
            qv = sign2 * nB - ratio * sign1 * nA
            aa = float(qv @ qv - (ratio + 1.0) ** 2)
            bb = float(2.0 * c @ qv)
            cc = float(c @ c)
            roots: list[float] = []
            if abs(aa) < 1e-14:
                if abs(bb) > 1e-14:
                    roots = [-cc / bb]
            else:
                disc = bb * bb - 4.0 * aa * cc
                if disc >= 0:
                    sd = sqrt(max(0.0, disc))
                    roots = [(-bb - sd) / (2.0 * aa), (-bb + sd) / (2.0 * aa)]
            for r2 in roots:
                if r2 <= 1e-9:
                    continue
                r1 = ratio * r2
                C1 = A + sign1 * r1 * nA
                C2 = B + sign2 * r2 * nB
                dvec = C2 - C1
                dist = np.linalg.norm(dvec)
                if abs(dist - (r1 + r2)) > 1e-7:
                    continue
                e = dvec / dist
                J = C1 + r1 * e
                ra = unit(A - C1)
                rb = unit(B - C2)
                rj1 = unit(J - C1)
                rj2 = unit(J - C2)
                dir1 = 1 if np.dot(rot90(ra), tA) > 0 else -1
                dir2 = 1 if np.dot(rot90(rb), tB) > 0 else -1
                if np.dot(dir1 * rot90(ra), tA) < 1 - 1e-8:
                    continue
                if np.dot(dir2 * rot90(rb), tB) < 1 - 1e-8:
                    continue
                if np.dot(dir1 * rot90(rj1), dir2 * rot90(rj2)) < 1 - 1e-8:
                    continue
                a1 = atan2(ra[1], ra[0])
                aj1 = atan2(rj1[1], rj1[0])
                aj2 = atan2(rj2[1], rj2[0])
                ab = atan2(rb[1], rb[0])
                sw1 = directed_sweep(a1, aj1, dir1)
                sw2 = directed_sweep(aj2, ab, dir2)
                if sw1 <= 1e-10 or sw2 <= 1e-10:
                    continue
                out.append(BiarcGeometry(ratio, r1, r2, C1, C2, J, a1, aj2, dir1, dir2, sw1, sw2))
    return out


class TurnPath(Path):
    """Inbound spiral, two-circle S-biarc, and centrally symmetric outbound spiral."""

    def __init__(
        self,
        pitch: float = 1.7,
        turn_radius: float = 4.5,
        ratio: float = 2.0,
        theta_in: float | None = None,
        theta_out: float | None = None,
        candidate_index: int | None = None,
    ):
        self.pitch = pitch
        self.a = pitch / (2.0 * pi)
        self.turn_radius = turn_radius
        self.theta_e = turn_radius / self.a
        self.theta_in = self.theta_e if theta_in is None else float(theta_in)
        self.theta_out = self.theta_e if theta_out is None else float(theta_out)
        if not (0.0 < self.theta_in <= self.theta_e + 1e-12 and 0.0 < self.theta_out <= self.theta_e + 1e-12):
            raise ValueError("spiral-circle tangency points must lie inside the turning disk")
        self.s_in = spiral_arc_primitive(self.theta_in, self.a)
        self.s_out = spiral_arc_primitive(self.theta_out, self.a)
        self.A = spiral_xy(self.theta_in, self.a)
        self.B = -spiral_xy(self.theta_out, self.a)
        self.tA = -unit(spiral_dtheta(self.theta_in, self.a))
        self.tB = -unit(spiral_dtheta(self.theta_out, self.a))
        candidates = biarc_candidates(self.A, self.B, self.tA, self.tB, ratio)
        feasible = [g for g in candidates if self._inside_disk(g)]
        if not feasible:
            raise ValueError(f"no disk-feasible S-biarc for ratio={ratio}")
        feasible.sort(key=lambda g: g.length)
        self.geometry = feasible[0 if candidate_index is None else candidate_index]
        self.L1 = self.geometry.length1
        self.L = self.geometry.length

    def _arc_point(self, center: np.ndarray, radius: float, start_angle: float, direction: int, length: float) -> np.ndarray:
        ang = start_angle + direction * length / radius
        return center + radius * np.array([cos(ang), sin(ang)])

    def _inside_disk(self, g: BiarcGeometry) -> bool:
        vals = []
        for frac in np.linspace(0.0, 1.0, 301):
            vals.append(np.linalg.norm(self._arc_point(g.center1, g.radius1, g.start1_angle, g.direction1, frac * g.length1)))
            vals.append(np.linalg.norm(self._arc_point(g.center2, g.radius2, g.start2_angle, g.direction2, frac * g.length2)))
        return max(vals) <= self.turn_radius + 1e-8

    def _theta_inbound(self, q: float) -> float:
        # q<=0 and increases inward to theta_in.
        return theta_for_primitive(self.s_in - q, self.a, self.theta_in)

    def _theta_outbound(self, q: float) -> float:
        # q>=L and increases outward from theta_out.
        return theta_for_primitive(self.s_out + (q - self.L), self.a, self.theta_out)

    def pos(self, q: float) -> np.ndarray:
        g = self.geometry
        if q <= 0:
            return spiral_xy(self._theta_inbound(q), self.a)
        if q <= self.L1:
            return self._arc_point(g.center1, g.radius1, g.start1_angle, g.direction1, q)
        if q <= self.L:
            return self._arc_point(g.center2, g.radius2, g.start2_angle, g.direction2, q - self.L1)
        return -spiral_xy(self._theta_outbound(q), self.a)

    def tangent(self, q: float) -> np.ndarray:
        g = self.geometry
        if q <= 0:
            th = self._theta_inbound(q)
            return -unit(spiral_dtheta(th, self.a))
        if q <= self.L1:
            p = self.pos(q)
            return g.direction1 * rot90(unit(p - g.center1))
        if q <= self.L:
            p = self.pos(q)
            return g.direction2 * rot90(unit(p - g.center2))
        th = self._theta_outbound(q)
        return -unit(spiral_dtheta(th, self.a))


def previous_q(path: Path, q_front: float, chord: float) -> float:
    """Closest path coordinate behind q_front at the required chord distance."""
    p_front = path.pos(q_front)

    def f(q: float) -> float:
        return float(np.linalg.norm(p_front - path.pos(q)) - chord)

    def radial_derivative(q: float) -> float:
        # The sign is the derivative of distance with respect to the trailing
        # path coordinate (the positive distance factor is omitted).
        return float((path.pos(q) - p_front) @ path.tangent(q))

    # Merely expanding until an endpoint has f>0 can jump over a narrow
    # positive lobe on a tight circular arc.  Detect the first distance
    # maximum as well; if it reaches the chord, its forward-side root is the
    # physically closest trailing handle.
    delta = chord
    q_near = q_front
    f_near = -chord
    g_near = -1.0
    for _ in range(100):
        q_far = q_front - delta
        f_far = f(q_far)
        g_far = radial_derivative(q_far)
        if f_far > 0.0:
            return brentq(f, q_far, q_near, xtol=2e-13, rtol=2e-14, maxiter=100)
        if g_near < 0.0 <= g_far:
            q_peak = brentq(radial_derivative, q_far, q_near, xtol=2e-13, rtol=2e-14, maxiter=100)
            if f(q_peak) >= -1e-13:
                return brentq(f, q_peak, q_near, xtol=2e-13, rtol=2e-14, maxiter=100)
        q_near, f_near, g_near = q_far, f_far, g_far
        delta *= 1.35
    raise RuntimeError("failed to bracket previous handle")


def solve_chain(path: Path, q_head: float, head_speed: float = 1.0) -> dict[str, np.ndarray]:
    q = np.empty(N_HANDLES)
    xy = np.empty((N_HANDLES, 2))
    tangent = np.empty((N_HANDLES, 2))
    signed_speed = np.empty(N_HANDLES)
    q[0] = q_head
    xy[0] = path.pos(q_head)
    tangent[0] = path.tangent(q_head)
    signed_speed[0] = head_speed
    for i, chord in enumerate(SPACINGS, start=1):
        q[i] = previous_q(path, q[i - 1], float(chord))
        xy[i] = path.pos(q[i])
        tangent[i] = path.tangent(q[i])
        D = xy[i] - xy[i - 1]
        den = float(D @ tangent[i])
        num = float(D @ tangent[i - 1])
        if abs(den) < 1e-12:
            raise FloatingPointError(f"velocity constraint singular at handle {i}")
        signed_speed[i] = signed_speed[i - 1] * num / den
    return {"q": q, "xy": xy, "tangent": tangent, "signed_speed": signed_speed, "speed": np.abs(signed_speed)}


def board_rectangles(xy: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    p0, p1 = xy[:-1], xy[1:]
    centers = 0.5 * (p0 + p1)
    axes_u = (p1 - p0) / SPACINGS[:, None]
    axes_v = np.column_stack((-axes_u[:, 1], axes_u[:, 0]))
    return centers, axes_u, axes_v


def pair_sat_gap(centers: np.ndarray, u: np.ndarray, v: np.ndarray, i: int, j: int) -> float:
    delta = centers[j] - centers[i]
    vals = []
    for axis in (u[i], v[i], u[j], v[j]):
        center_distance = abs(float(delta @ axis))
        radius_i = HALF_LENGTHS[i] * abs(float(u[i] @ axis)) + 0.5 * WIDTH * abs(float(v[i] @ axis))
        radius_j = HALF_LENGTHS[j] * abs(float(u[j] @ axis)) + 0.5 * WIDTH * abs(float(v[j] @ axis))
        vals.append(center_distance - radius_i - radius_j)
    return max(vals)


def minimum_collision_gap(xy: np.ndarray, broadphase: float = 5.0) -> tuple[float, tuple[int, int]]:
    centers, u, v = board_rectangles(xy)
    diff = centers[:, None, :] - centers[None, :, :]
    d2 = np.einsum("ijk,ijk->ij", diff, diff)
    ii, jj = np.triu_indices(N_BOARDS, k=2)
    mask = d2[ii, jj] <= broadphase * broadphase
    pairs = zip(ii[mask].tolist(), jj[mask].tolist())
    best_gap = float("inf")
    best_pair = (-1, -1)
    for i, j in pairs:
        gap = pair_sat_gap(centers, u, v, i, j)
        if gap < best_gap:
            best_gap, best_pair = gap, (i, j)
    return best_gap, best_pair


def chain_residuals(solution: dict[str, np.ndarray]) -> dict[str, float]:
    lengths = np.linalg.norm(np.diff(solution["xy"], axis=0), axis=1)
    return {
        "max_chord_abs": float(np.max(np.abs(lengths - SPACINGS))),
        "max_tangent_norm_abs": float(np.max(np.abs(np.linalg.norm(solution["tangent"], axis=1) - 1.0))),
        "min_signed_speed": float(np.min(solution["signed_speed"])),
        "max_speed": float(np.max(solution["speed"])),
    }


def first_collision(path: Path, q_start: float, q_stop: float, coarse_step: float = 1.0) -> dict[str, object]:
    cache: dict[float, tuple[float, tuple[int, int]]] = {}

    def evaluate(qh: float) -> tuple[float, tuple[int, int]]:
        key = round(float(qh), 12)
        if key not in cache:
            cache[key] = minimum_collision_gap(solve_chain(path, qh)["xy"])
        return cache[key]

    q_prev = q_start
    g_prev, pair_prev = evaluate(q_prev)
    if g_prev <= 0:
        return {"q": q_prev, "gap": g_prev, "pair": pair_prev, "bracket": [q_prev, q_prev]}
    q = q_start + coarse_step
    while q <= q_stop + 1e-12:
        g, pair = evaluate(min(q, q_stop))
        if g <= 0:
            root = brentq(lambda z: evaluate(z)[0], q_prev, min(q, q_stop), xtol=1e-10, rtol=1e-12)
            gr, pr = evaluate(root)
            return {"q": root, "gap": gr, "pair": pr, "bracket": [q_prev, min(q, q_stop)]}
        q_prev, g_prev, pair_prev = min(q, q_stop), g, pair
        if q_prev >= q_stop:
            break
        q += coarse_step
    return {"q": None, "gap": g_prev, "pair": pair_prev, "bracket": None}


def sample_solutions(path: Path, head_coordinates: Iterable[float], head_speed: float = 1.0) -> list[dict[str, np.ndarray]]:
    return [solve_chain(path, float(q), head_speed=head_speed) for q in head_coordinates]
