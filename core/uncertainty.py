"""
Uncertainty propagation for engineering calculations.
Uses Monte Carlo sampling to produce probability distributions.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Optional

try:
    import numpy as np
    _HAS_NUMPY = True
except ImportError:  # pragma: no cover
    _HAS_NUMPY = False


@dataclass
class UncertainParam:
    """A parameter with uncertainty."""
    nominal: float
    cov: float = 0.05         # coefficient of variation (std / mean)
    distribution: str = "normal"  # "normal", "lognormal", "uniform"
    min_val: Optional[float] = None  # for uniform or truncated normal
    max_val: Optional[float] = None


@dataclass
class MCResult:
    """Monte Carlo uncertainty result."""
    nominal_result: float
    mean: float
    std: float
    p05: float      # 5th percentile
    p50: float      # median
    p95: float      # 95th percentile
    cov: float      # coefficient of variation of the result
    p_failure: float  # P(result < limit) if limit provided, else 0.0
    n_samples: int
    parameter_name: str = ""
    unit: str = ""


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _sample(param: UncertainParam, n: int, rng: "np.random.Generator") -> "np.ndarray":
    """Draw *n* samples from an UncertainParam."""
    mu = param.nominal
    sigma = abs(mu) * param.cov if mu != 0 else param.cov

    dist = param.distribution.lower()

    if dist == "lognormal":
        # parameterise via the nominal mean and cov
        sigma_ln = math.sqrt(math.log(1.0 + param.cov ** 2))
        mu_ln = math.log(abs(mu)) - 0.5 * sigma_ln ** 2
        samples = rng.lognormal(mean=mu_ln, sigma=sigma_ln, size=n)
        if mu < 0:
            samples = -samples

    elif dist == "uniform":
        lo = param.min_val if param.min_val is not None else mu - math.sqrt(3) * sigma
        hi = param.max_val if param.max_val is not None else mu + math.sqrt(3) * sigma
        samples = rng.uniform(lo, hi, size=n)

    else:  # normal (default)
        samples = rng.normal(loc=mu, scale=sigma, size=n)
        # Apply bounds if provided (truncate by resampling once)
        if param.min_val is not None:
            samples = np.where(samples < param.min_val, param.min_val, samples)
        if param.max_val is not None:
            samples = np.where(samples > param.max_val, param.max_val, samples)

    return samples


def _build_mc_result(
    nominal_result: float,
    samples: "np.ndarray",
    failure_limit: Optional[float] = None,
    parameter_name: str = "",
    unit: str = "",
) -> MCResult:
    mean = float(np.mean(samples))
    std = float(np.std(samples, ddof=1))
    cov_result = std / abs(mean) if mean != 0 else 0.0
    p05 = float(np.percentile(samples, 5))
    p50 = float(np.percentile(samples, 50))
    p95 = float(np.percentile(samples, 95))

    if failure_limit is not None:
        p_fail = float(np.mean(samples < failure_limit))
    else:
        p_fail = 0.0

    return MCResult(
        nominal_result=round(nominal_result, 6),
        mean=round(mean, 6),
        std=round(std, 6),
        p05=round(p05, 6),
        p50=round(p50, 6),
        p95=round(p95, 6),
        cov=round(cov_result, 6),
        p_failure=round(p_fail, 8),
        n_samples=len(samples),
        parameter_name=parameter_name,
        unit=unit,
    )


# ---------------------------------------------------------------------------
# Public functions
# ---------------------------------------------------------------------------

def mc_pressure_vessel_thickness(
    P: UncertainParam,
    R: UncertainParam,
    S: UncertainParam,
    E: float = 1.0,
    n_samples: int = 10_000,
    seed: int = 42,
    failure_limit_mm: Optional[float] = None,
) -> MCResult:
    """
    Monte Carlo for ASME UG-27 cylindrical shell thickness.

    t = P * R / (S * E - 0.6 * P)

    Parameters
    ----------
    P : UncertainParam   Design pressure [MPa]
    R : UncertainParam   Inside radius [mm]
    S : UncertainParam   Allowable stress [MPa]
    E : float            Joint efficiency (deterministic, 0 < E ≤ 1)
    n_samples : int      Number of Monte Carlo samples
    seed : int           RNG seed for reproducibility
    failure_limit_mm :   If provided, compute P(t < failure_limit_mm)

    Returns
    -------
    MCResult for wall thickness [mm]
    """
    if not _HAS_NUMPY:
        raise ImportError("numpy is required for Monte Carlo calculations")

    rng = np.random.default_rng(seed)

    p_s = _sample(P, n_samples, rng)
    r_s = _sample(R, n_samples, rng)
    s_s = _sample(S, n_samples, rng)

    # Clip to physically meaningful values
    p_s = np.clip(p_s, 1e-6, None)
    r_s = np.clip(r_s, 1e-6, None)
    s_s = np.clip(s_s, 1e-6, None)

    denom = s_s * E - 0.6 * p_s
    # Where denom ≤ 0 the formula is not valid; replace with large value
    valid = denom > 0
    t_samples = np.where(valid, p_s * r_s / denom, np.nan)

    # Drop NaN before statistics (invalid samples are rare edge cases)
    t_valid = t_samples[~np.isnan(t_samples)]
    if len(t_valid) == 0:
        raise ValueError("All Monte Carlo samples produced invalid (denom ≤ 0) results")

    # Nominal result (deterministic UG-27)
    denom_nom = S.nominal * E - 0.6 * P.nominal
    t_nominal = P.nominal * R.nominal / denom_nom if denom_nom > 0 else float("nan")

    return _build_mc_result(
        nominal_result=t_nominal,
        samples=t_valid,
        failure_limit=failure_limit_mm,
        parameter_name="wall_thickness",
        unit="mm",
    )


def mc_fad_assessment(
    Kr_nominal: float,
    Lr_nominal: float,
    Kr_cov: float = 0.10,
    Lr_cov: float = 0.10,
    n_samples: int = 10_000,
    seed: int = 42,
) -> dict:
    """
    Monte Carlo FAD assessment.

    Samples Kr and Lr with normal distributions and checks each point against
    the BS 7910 Level 1 FAD curve:
        Kr_lim = (1 - 0.14*Lr^2) * (0.3 + 0.7*exp(-0.65*Lr^6))

    A sample is 'unsafe' when Kr >= Kr_lim (or Lr >= 1.0).

    Returns
    -------
    dict with keys:
        p_failure   – probability of assessment point being outside FAD
        mean_margin – mean of (Kr_lim - Kr) / Kr_lim
        p05_margin  – 5th percentile of margin
        p95_margin  – 95th percentile of margin
        n_samples
    """
    if not _HAS_NUMPY:
        raise ImportError("numpy is required for Monte Carlo calculations")

    rng = np.random.default_rng(seed)

    kr_std = Kr_nominal * Kr_cov
    lr_std = Lr_nominal * Lr_cov

    kr_s = rng.normal(loc=Kr_nominal, scale=kr_std, size=n_samples)
    lr_s = rng.normal(loc=Lr_nominal, scale=lr_std, size=n_samples)

    # Clip negatives
    kr_s = np.clip(kr_s, 0.0, None)
    lr_s = np.clip(lr_s, 0.0, None)

    # BS 7910 Level 1 FAD line (vectorised)
    kr_lim = np.where(
        lr_s > 1.0,
        0.0,
        (1.0 - 0.14 * lr_s ** 2) * (0.3 + 0.7 * np.exp(-0.65 * lr_s ** 6)),
    )

    # Unsafe: Kr >= Kr_lim  (also unsafe where Lr > 1 since Kr_lim = 0)
    unsafe = (kr_s >= kr_lim) | (lr_s > 1.0)
    p_failure = float(np.mean(unsafe))

    # Safety margin: (Kr_lim - Kr) / Kr_lim  (positive = safe)
    with np.errstate(invalid="ignore", divide="ignore"):
        margin = np.where(kr_lim > 0, (kr_lim - kr_s) / kr_lim, -1.0)

    return {
        "p_failure": round(p_failure, 8),
        "mean_margin": round(float(np.mean(margin)), 6),
        "p05_margin": round(float(np.percentile(margin, 5)), 6),
        "p95_margin": round(float(np.percentile(margin, 95)), 6),
        "n_samples": n_samples,
    }


def mc_fatigue_life(
    stress_amplitude: UncertainParam,
    curve_name: str,
    n_samples: int = 10_000,
    seed: int = 42,
) -> MCResult:
    """
    Monte Carlo fatigue life from an S-N curve with stress uncertainty.

    Uses the SNcurve.cycles() method from core.fatigue.SN_CURVES to map each
    sampled stress amplitude to a cycle count.  The result distribution is
    returned in linear cycles; log10(N) statistics are also embedded in the
    MCResult (mean / std reflect log10 space via the MCResult fields for std).

    Parameters
    ----------
    stress_amplitude : UncertainParam  Stress amplitude [MPa]
    curve_name : str                   Key in core.fatigue.SN_CURVES
    n_samples : int
    seed : int

    Returns
    -------
    MCResult for cycles_to_failure (linear)
    """
    if not _HAS_NUMPY:
        raise ImportError("numpy is required for Monte Carlo calculations")

    from core.fatigue import SN_CURVES

    if curve_name not in SN_CURVES:
        raise ValueError(
            f"Unknown S-N curve '{curve_name}'. "
            f"Available: {list(SN_CURVES.keys())}"
        )

    curve = SN_CURVES[curve_name]
    rng = np.random.default_rng(seed)
    sa_s = _sample(stress_amplitude, n_samples, rng)
    sa_s = np.clip(sa_s, 1e-3, None)  # stress must be positive

    # Evaluate S-N for each sample (vectorised via formula, not loop)
    endurance = curve.endurance_limit_mpa
    b = curve.slope_b
    n_ref = curve.ref_cycles
    s_ref = curve.ref_stress_mpa

    if endurance is not None:
        above_endurance = sa_s > endurance
    else:
        above_endurance = np.ones(n_samples, dtype=bool)

    # N = n_ref * (s_ref / sa)^(1/|b|)
    exponent = 1.0 / abs(b)
    n_s = np.where(
        above_endurance,
        n_ref * (s_ref / sa_s) ** exponent,
        np.inf,
    )
    # Cap infinite-life samples at 1e12 for numerical purposes
    n_s = np.where(np.isinf(n_s), 1e12, n_s)
    n_s = np.clip(n_s, 1.0, None)

    # Nominal result
    nom_result = curve.cycles(stress_amplitude.nominal)
    nominal_cycles = (
        nom_result.cycles_to_failure if not nom_result.infinite_life else 1e12
    )

    result = _build_mc_result(
        nominal_result=nominal_cycles,
        samples=n_s,
        failure_limit=None,
        parameter_name="cycles_to_failure",
        unit="cycles",
    )
    return result


def mc_remaining_life(
    wall_thickness_mm: UncertainParam,
    corrosion_rate_mm_yr: UncertainParam,
    min_thickness_mm: float,
    n_samples: int = 10_000,
    seed: int = 42,
) -> MCResult:
    """
    Monte Carlo remaining life: life = (t - t_min) / rate  [years].

    Parameters
    ----------
    wall_thickness_mm   : UncertainParam  Current wall thickness
    corrosion_rate_mm_yr: UncertainParam  Corrosion rate [mm/yr]
    min_thickness_mm    : float           Retirement/minimum thickness
    n_samples           : int
    seed                : int

    Returns
    -------
    MCResult for remaining life [years].
    p_failure = P(life <= 0), i.e. already at or below retirement.
    """
    if not _HAS_NUMPY:
        raise ImportError("numpy is required for Monte Carlo calculations")

    rng = np.random.default_rng(seed)

    t_s = _sample(wall_thickness_mm, n_samples, rng)
    r_s = _sample(corrosion_rate_mm_yr, n_samples, rng)

    # Rate must be positive for corrosion; handle near-zero
    r_s = np.clip(r_s, 1e-9, None)

    life_s = (t_s - min_thickness_mm) / r_s

    nominal_life = (
        (wall_thickness_mm.nominal - min_thickness_mm) / corrosion_rate_mm_yr.nominal
        if corrosion_rate_mm_yr.nominal > 0
        else float("inf")
    )

    return _build_mc_result(
        nominal_result=nominal_life,
        samples=life_s,
        failure_limit=0.0,   # P(already expired)
        parameter_name="remaining_life",
        unit="years",
    )
