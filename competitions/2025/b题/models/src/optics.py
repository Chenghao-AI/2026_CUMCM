from __future__ import annotations

import numpy as np


def sic_index(
    wavenumber_cm1: np.ndarray,
    plasma_cm1: float,
    plasma_damping_cm1: float,
    *,
    eps_inf: float,
    to_cm1: float,
    lo_cm1: float,
    gamma_to_cm1: float,
    gamma_lo_cm1: float,
) -> np.ndarray:
    v = np.asarray(wavenumber_cm1, dtype=float)
    phonon = eps_inf * (
        (lo_cm1**2 - v**2 - 1j * gamma_lo_cm1 * v)
        / (to_cm1**2 - v**2 - 1j * gamma_to_cm1 * v)
    )
    drude = plasma_cm1**2 / (v**2 + 1j * plasma_damping_cm1 * v)
    n = np.sqrt(phonon - drude + 0j)
    return np.where(np.imag(n) < 0, -n, n)


def si_drude_index(
    wavenumber_cm1: np.ndarray,
    plasma_cm1: float,
    damping_cm1: float,
    *,
    eps_inf: float = 11.704,
) -> np.ndarray:
    """Complex refractive index of doped silicon in wavenumber units.

    The fitted plasma and damping wavenumbers are effective optical
    parameters.  Carrier density conversion therefore requires an explicit
    effective-mass assumption and is reported separately from the fit.
    """
    v = np.asarray(wavenumber_cm1, dtype=float)
    dielectric = eps_inf - plasma_cm1**2 / (v**2 + 1j * damping_cm1 * v)
    n = np.sqrt(dielectric + 0j)
    return np.where(np.imag(n) < 0, -n, n)


def _cosine_in_medium(n0: complex, sin_theta0: float, n: np.ndarray) -> np.ndarray:
    value = np.sqrt(1.0 - (n0 * sin_theta0 / n) ** 2 + 0j)
    return np.where(np.real(value) < 0, -value, value)


def _interface_coefficients(
    ni: np.ndarray,
    ci: np.ndarray,
    nj: np.ndarray,
    cj: np.ndarray,
    polarization: str,
) -> np.ndarray:
    if polarization == "s":
        return (ni * ci - nj * cj) / (ni * ci + nj * cj)
    if polarization == "p":
        return (nj * ci - ni * cj) / (nj * ci + ni * cj)
    raise ValueError(polarization)


def _interface_transmission(
    ni: np.ndarray,
    ci: np.ndarray,
    nj: np.ndarray,
    cj: np.ndarray,
    polarization: str,
) -> np.ndarray:
    if polarization == "s":
        return 2.0 * ni * ci / (ni * ci + nj * cj)
    if polarization == "p":
        return 2.0 * ni * ci / (nj * ci + ni * cj)
    raise ValueError(polarization)


def layer_reflectance(
    wavenumber_cm1: np.ndarray,
    incidence_deg: float,
    thickness_um: float,
    n_layer: np.ndarray,
    n_substrate: np.ndarray,
    *,
    multibeam: bool,
) -> np.ndarray:
    v = np.asarray(wavenumber_cm1, dtype=float)
    n0 = np.ones_like(v, dtype=complex)
    theta0 = np.deg2rad(incidence_deg)
    c0 = np.full_like(v, np.cos(theta0), dtype=complex)
    s0 = float(np.sin(theta0))
    c1 = _cosine_in_medium(1.0 + 0j, s0, n_layer)
    c2 = _cosine_in_medium(1.0 + 0j, s0, n_substrate)
    beta = 2.0 * np.pi * v * (thickness_um * 1e-4) * n_layer * c1
    propagation = np.exp(2j * beta)

    reflectances = []
    for pol in ("s", "p"):
        r01 = _interface_coefficients(n0, c0, n_layer, c1, pol)
        r12 = _interface_coefficients(n_layer, c1, n_substrate, c2, pol)
        if multibeam:
            amplitude = (r01 + r12 * propagation) / (1.0 + r01 * r12 * propagation)
        else:
            t01 = _interface_transmission(n0, c0, n_layer, c1, pol)
            t10 = _interface_transmission(n_layer, c1, n0, c0, pol)
            amplitude = r01 + t01 * t10 * r12 * propagation
        reflectances.append(np.abs(amplitude) ** 2)
    return np.real(0.5 * (reflectances[0] + reflectances[1]))
