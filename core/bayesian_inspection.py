"""
Bayesian Inspection Planning: POD curves, RBI, remaining-life posterior.
Follows API 580/581 and ASME PCC-3 framework.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Optional

import numpy as np

# ---------------------------------------------------------------------------
# Internal helpers (mirror probabilistic.py style — no scipy hard dependency)
# ---------------------------------------------------------------------------

def _norm_cdf(x: float) -> float:
    """Standard normal CDF via math.erf."""
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _norm_inv(p: float) -> float:
    """Rational-approximation inverse normal CDF (Abramowitz & Stegun 26.2.17)."""
    if p <= 0.0:
        return -8.0
    if p >= 1.0:
        return 8.0
    if p > 0.5:
        return -_norm_inv(1.0 - p)
    t = math.sqrt(-2.0 * math.log(p))
    c0, c1, c2 = 2.515517, 0.802853, 0.010328
    d1, d2, d3 = 1.432788, 0.189269, 0.001308
    return -(t - (c0 + c1 * t + c2 * t**2) /
             (1.0 + d1 * t + d2 * t**2 + d3 * t**3))


def _lognorm_pdf(x: float, mu: float, sigma: float) -> float:
    """Lognormal PDF with underlying normal parameters mu, sigma."""
    if x <= 0.0:
        return 0.0
    z = (math.log(x) - mu) / sigma
    return math.exp(-0.5 * z * z) / (x * sigma * math.sqrt(2.0 * math.pi))


def _lognorm_cdf(x: float, mu: float, sigma: float) -> float:
    """Lognormal CDF."""
    if x <= 0.0:
        return 0.0
    return _norm_cdf((math.log(x) - mu) / sigma)


# ---------------------------------------------------------------------------
# Part 1: POD Curves
# ---------------------------------------------------------------------------

@dataclass
class PODCurve:
    """
    Probability of Detection curve for an NDE method.

    model="logistic" uses a linear logistic on raw crack size:
        POD(a) = 1 / (1 + exp(-k * (a - a50)))   where k = ln(9) / (a90 - a50)

    model="log-normal" uses a logistic on log(a) (log-linear):
        POD(a) = 1 / (1 + exp(-b * (ln(a) - ln(a50))))   where b = ln(9) / (ln(a90) - ln(a50))
    """
    method: str          # display name, e.g. "Phased Array UT"
    a90: float           # crack size (mm) giving 90 % POD
    a50: float           # crack size (mm) giving 50 % POD
    model: str = "logistic"   # "logistic" | "log-normal"

    def pod(self, crack_size_mm: float) -> float:
        """Return P(detect | crack_size_mm) in [0, 1]."""
        if crack_size_mm <= 0.0:
            return 0.0
        if self.model == "log-normal":
            if crack_size_mm <= 0.0:
                return 0.0
            b = math.log(9.0) / (math.log(self.a90) - math.log(self.a50))
            return 1.0 / (1.0 + math.exp(-b * (math.log(crack_size_mm) - math.log(self.a50))))
        else:  # logistic (default)
            k = math.log(9.0) / (self.a90 - self.a50)
            return 1.0 / (1.0 + math.exp(-k * (crack_size_mm - self.a50)))

    def pod_curve(self, sizes: list[float]) -> list[float]:
        """Return POD for a list of crack sizes."""
        return [self.pod(a) for a in sizes]


# Pre-defined NDE method POD parameters (ASME XI / EPRI MRP literature)
POD_CURVES: dict[str, PODCurve] = {
    "UT_manual":  PODCurve("Manual UT",         a90=6.0,  a50=3.0),
    "UT_auto":    PODCurve("Automated UT",       a90=3.0,  a50=1.5),
    "PAUT":       PODCurve("Phased Array UT",    a90=2.0,  a50=1.0),
    "TOFD":       PODCurve("TOFD",               a90=1.5,  a50=0.8),
    "RT":         PODCurve("Radiography",        a90=4.0,  a50=2.0),
    "MT":         PODCurve("Magnetic Particle",  a90=2.0,  a50=1.0),
    "PT":         PODCurve("Liquid Penetrant",   a90=2.0,  a50=1.0),
    "VT":         PODCurve("Visual Testing",     a90=15.0, a50=8.0),
    "ET":         PODCurve("Eddy Current",       a90=1.0,  a50=0.5),
}


# ---------------------------------------------------------------------------
# Part 2: Defect Size Distribution (Prior -> Posterior)
# ---------------------------------------------------------------------------

@dataclass
class DefectDistribution:
    """
    Lognormal distribution describing defect / flaw sizes (mm).

    Parameterised by the mean and standard deviation *of the defect sizes*
    (not of the underlying normal).  Internally we store mu/sigma of the
    underlying normal for efficient computation.
    """
    mean_mm: float
    std_mm: float
    distribution: str = "lognormal"

    def __post_init__(self) -> None:
        if self.mean_mm <= 0.0:
            raise ValueError("mean_mm must be positive")
        if self.std_mm <= 0.0:
            raise ValueError("std_mm must be positive")

    @property
    def log_mean(self) -> float:
        """mu of the underlying normal distribution."""
        cv2 = (self.std_mm / self.mean_mm) ** 2
        return math.log(self.mean_mm) - 0.5 * math.log(1.0 + cv2)

    @property
    def log_std(self) -> float:
        """sigma of the underlying normal distribution."""
        cv2 = (self.std_mm / self.mean_mm) ** 2
        return math.sqrt(math.log(1.0 + cv2))

    def pdf(self, a: float) -> float:
        """Probability density at crack size a (mm)."""
        return _lognorm_pdf(a, self.log_mean, self.log_std)

    def cdf(self, a: float) -> float:
        """CDF: P(defect <= a)."""
        return _lognorm_cdf(a, self.log_mean, self.log_std)

    def p_exceed(self, a_critical: float) -> float:
        """P(defect > a_critical)."""
        return 1.0 - self.cdf(a_critical)

    def update_with_inspection(
        self,
        pod_curve: PODCurve,
        inspection_found_defect: bool,
        found_size_mm: Optional[float] = None,
    ) -> "DefectDistribution":
        """
        Bayesian update after an inspection result.

        If defect NOT found:
            Posterior f_post(a) ∝ (1 - POD(a)) * f_prior(a)
            Fit a new lognormal to the posterior by matching mean & variance.

        If defect found:
            If found_size_mm given: posterior is a tight distribution centred
            on the measured size (measurement uncertainty ~10 % of size).
            Otherwise: posterior mean unchanged (no size information).
        """
        if inspection_found_defect:
            if found_size_mm is not None and found_size_mm > 0.0:
                # Posterior is tight lognormal centred on measurement
                sigma_meas = max(0.1 * found_size_mm, 0.05)
                return DefectDistribution(
                    mean_mm=found_size_mm,
                    std_mm=sigma_meas,
                )
            # Defect found but no size measurement — keep prior
            return DefectDistribution(mean_mm=self.mean_mm, std_mm=self.std_mm)

        # "No find" Bayesian update via numerical integration
        # Discretize 0.01 mm to 100 mm (1000 log-spaced points)
        a_vals = np.logspace(math.log10(0.01), math.log10(100.0), 1000)

        f_prior = np.array([self.pdf(float(a)) for a in a_vals])
        likelihood = np.array([1.0 - pod_curve.pod(float(a)) for a in a_vals])

        unnorm = f_prior * likelihood

        # Numerical integration for normalisation (trapezoidal)
        norm_const = float(np.trapz(unnorm, a_vals))
        if norm_const <= 0.0:
            # Degenerate: return prior unchanged
            return DefectDistribution(mean_mm=self.mean_mm, std_mm=self.std_mm)

        f_post = unnorm / norm_const

        # Compute posterior mean and variance
        post_mean = float(np.trapz(a_vals * f_post, a_vals))
        post_var  = float(np.trapz(a_vals**2 * f_post, a_vals)) - post_mean**2
        post_std  = math.sqrt(max(post_var, 1e-10))

        # Guard against degenerate results
        if post_mean <= 0.0 or not math.isfinite(post_mean):
            return DefectDistribution(mean_mm=self.mean_mm, std_mm=self.std_mm)

        return DefectDistribution(
            mean_mm=max(post_mean, 1e-4),
            std_mm=max(post_std, 1e-4),
        )


# ---------------------------------------------------------------------------
# Part 3: Remaining Life Distribution
# ---------------------------------------------------------------------------

@dataclass
class RemainingLifeModel:
    """
    Probabilistic remaining life model with Bayesian updating.

    ``corrosion_rate_prior`` is a DefectDistribution used to represent the
    uncertainty in the corrosion/wear rate (mm/yr) — lognormal is appropriate
    for positive-valued rate parameters.
    """
    wall_thickness_mm: float
    min_allowable_mm: float
    corrosion_rate_prior: DefectDistribution
    inspection_history: list[dict] = field(default_factory=list)

    def __post_init__(self) -> None:
        # Keep a mutable copy of the posterior that gets updated
        self._rate_posterior = DefectDistribution(
            mean_mm=self.corrosion_rate_prior.mean_mm,
            std_mm=self.corrosion_rate_prior.std_mm,
        )

    @property
    def available_margin_mm(self) -> float:
        """Thickness margin available before reaching min-allowable."""
        return self.wall_thickness_mm - self.min_allowable_mm

    def remaining_life_distribution(self) -> dict:
        """
        Compute the remaining life distribution from the current rate posterior.

        Returns a dict with keys:
            mean_years, std_years, p10_years, p50_years, p90_years, p_expired
        """
        margin = self.available_margin_mm
        if margin <= 0.0:
            return {
                "mean_years": 0.0, "std_years": 0.0,
                "p10_years": 0.0, "p50_years": 0.0, "p90_years": 0.0,
                "p_expired": 1.0,
            }

        rate = self._rate_posterior
        mu_r   = rate.log_mean    # mu of ln(rate)
        sig_r  = rate.log_std     # sigma of ln(rate)

        # T = margin / R  where R ~ LogNormal(mu_r, sig_r)
        # => T ~ LogNormal(-mu_r + ln(margin), sig_r)
        mu_t  = math.log(margin) - mu_r
        sig_t = sig_r

        mean_t = math.exp(mu_t + 0.5 * sig_t**2)
        var_t  = (math.exp(sig_t**2) - 1.0) * math.exp(2.0 * mu_t + sig_t**2)
        std_t  = math.sqrt(var_t)

        def quantile(p: float) -> float:
            return math.exp(mu_t + sig_t * _norm_inv(p))

        p10 = quantile(0.10)
        p50 = quantile(0.50)
        p90 = quantile(0.90)

        # P(already expired) = P(T <= 0) — logNormal always positive, so 0 here
        # but we check if margin is very small relative to spread
        p_expired = _lognorm_cdf(0.001, mu_t, sig_t)  # effectively P(T < ~0)

        return {
            "mean_years": round(mean_t, 3),
            "std_years":  round(std_t,  3),
            "p10_years":  round(p10,    3),
            "p50_years":  round(p50,    3),
            "p90_years":  round(p90,    3),
            "p_expired":  round(p_expired, 6),
        }

    def update_with_inspection(
        self,
        method: str,
        found: bool,
        size_mm: Optional[float] = None,
    ) -> None:
        """
        Incorporate an inspection result into the rate posterior and record history.

        A "no-find" inspection implies the actual defect/wall-loss is smaller
        than the detection threshold, which updates our belief about the
        corrosion rate downward.
        """
        pod_curve = POD_CURVES.get(method)
        if pod_curve is None:
            pod_curve = POD_CURVES["UT_manual"]   # sensible fallback

        self._rate_posterior = self._rate_posterior.update_with_inspection(
            pod_curve=pod_curve,
            inspection_found_defect=found,
            found_size_mm=size_mm,
        )
        self.inspection_history.append({
            "method": method,
            "found": found,
            "size_mm": size_mm,
            "posterior_mean_rate": self._rate_posterior.mean_mm,
        })

    def optimal_next_inspection(self, max_pof: float = 0.01) -> dict:
        """
        Recommend years to next inspection such that P(failure) <= max_pof.

        Works by finding the year at which the unconditional probability of the
        remaining life being exhausted exceeds max_pof, then scheduling the
        inspection just before that threshold.

        Returns a dict with keys: years_to_next, recommended_date, rationale.
        """
        margin = self.available_margin_mm
        if margin <= 0.0:
            return {
                "years_to_next": 0.0,
                "recommended_date": date.today().isoformat(),
                "rationale": "Wall already at or below minimum allowable — immediate action required.",
            }

        rate = self._rate_posterior
        mu_r  = rate.log_mean
        sig_r = rate.log_std
        mu_t  = math.log(margin) - mu_r
        sig_t = sig_r

        # P(T < t) = Phi((ln(t) - mu_t) / sig_t)
        # Solve for t such that P(T < t) = max_pof
        # t_threshold = exp(mu_t + sig_t * Phi^{-1}(max_pof))
        z_target = _norm_inv(max_pof)
        t_threshold = math.exp(mu_t + sig_t * z_target)

        # Add a 10 % safety margin
        years_to_next = max(0.5, t_threshold * 0.90)

        recommended_date = (
            date.today() + timedelta(days=int(years_to_next * 365.25))
        ).isoformat()

        n_insp = len(self.inspection_history)
        rationale = (
            f"Based on lognormal remaining-life model with rate posterior "
            f"mean={rate.mean_mm:.3f} mm/yr, std={rate.std_mm:.3f} mm/yr. "
            f"P(failure) reaches {max_pof*100:.1f}% at {t_threshold:.1f} yr. "
            f"Inspection scheduled at {years_to_next:.1f} yr (10% safety margin). "
            f"Inspection history entries: {n_insp}."
        )
        return {
            "years_to_next":      round(years_to_next, 2),
            "recommended_date":   recommended_date,
            "rationale":          rationale,
        }


# ---------------------------------------------------------------------------
# Part 4: RBI Assessment (API 580/581)
# ---------------------------------------------------------------------------

# Generic Failure Frequencies from API 581 Table 3.1 (events/year)
GFF_TABLE: dict[str, float] = {
    "pressure_vessel":  8e-6,
    "heat_exchanger":   3e-5,
    "pipe_small":       1e-5,   # < 75 mm NPS
    "pipe_large":       3e-6,   # >= 75 mm NPS
    "pump":             2e-4,
    "tank":             1e-5,
    "compressor":       1e-4,
}

# Fluid cost proxies ($/kg) used in CoF estimate
_FLUID_COST: dict[str, float] = {
    "toxic":            50.0,
    "flammable_gas":    0.5,
    "flammable_liquid": 0.8,
    "non_flammable":    0.1,
}

# Cleanup + downtime base costs by fluid category ($)
_BASE_COF: dict[str, float] = {
    "toxic":            500_000.0,
    "flammable_gas":    200_000.0,
    "flammable_liquid": 150_000.0,
    "non_flammable":    50_000.0,
}


@dataclass
class RBIAssessment:
    """
    API 580/581 Risk-Based Inspection assessment for a single equipment item.

    Risk = PoF × CoF

    PoF = gff × DF × FMS
        gff : generic failure frequency (from GFF_TABLE, default pressure_vessel)
        DF  : damage factor
        FMS : management system factor (= management_factor)

    CoF (financial) = release_rate × fluid_cost_per_kg × 3600 (1-hr release) + base cleanup
    """
    equipment_tag:        str
    failure_mechanism:    str    # "general_corrosion" | "pitting" | "SCC" | "erosion" | "HIC"
    consequence_category: str    # "A" | "B" | "C" | "D"  (A = highest consequence)

    # PoF inputs
    damage_factor:    float      # dimensionless, from API 581 Table 4.1
    management_factor: float     # 0.1 (excellent) – 1.0 (poor)

    # CoF inputs
    fluid_category:    str       # see _FLUID_COST keys
    release_rate_kg_s: float

    # Optional: equipment type key into GFF_TABLE
    equipment_type: str = "pressure_vessel"

    def pof(self) -> float:
        """Probability of Failure (events/year) = gff × DF × FMS."""
        gff = GFF_TABLE.get(self.equipment_type, GFF_TABLE["pressure_vessel"])
        return gff * self.damage_factor * self.management_factor

    def cof_financial(self) -> float:
        """Consequence of Failure — simplified financial estimate ($)."""
        fluid_cost = _FLUID_COST.get(self.fluid_category, 1.0)
        base       = _BASE_COF.get(self.fluid_category, 50_000.0)
        # Assume a 1-hour release at given rate
        release_mass_kg = self.release_rate_kg_s * 3600.0
        return release_mass_kg * fluid_cost + base

    def risk_score(self) -> float:
        """Risk ($/year) = PoF × CoF_financial."""
        return self.pof() * self.cof_financial()

    def risk_matrix_position(self) -> tuple[str, str]:
        """
        Map PoF and CoF to API 581 5x5 risk matrix position.

        Returns (likelihood_category "1"-"5", consequence_category "A"-"E").
        Likelihood 1=lowest, 5=highest.  Consequence A=lowest, E=highest.
        """
        pof_val = self.pof()
        if pof_val < 1e-6:
            lik = "1"
        elif pof_val < 1e-5:
            lik = "2"
        elif pof_val < 1e-4:
            lik = "3"
        elif pof_val < 1e-3:
            lik = "4"
        else:
            lik = "5"

        cof_val = self.cof_financial()
        if cof_val < 10_000:
            con = "A"
        elif cof_val < 100_000:
            con = "B"
        elif cof_val < 500_000:
            con = "C"
        elif cof_val < 2_000_000:
            con = "D"
        else:
            con = "E"

        return lik, con

    def inspection_priority(self) -> str:
        """Return HIGH / MEDIUM / LOW based on risk score ($/yr)."""
        rs = self.risk_score()
        if rs > 5_000:
            return "HIGH"
        elif rs > 500:
            return "MEDIUM"
        return "LOW"

    @classmethod
    def from_condition_monitoring(
        cls,
        tag: str,
        mechanism: str,
        wall_mm: float,
        min_wall_mm: float,
        years_in_service: int,
        last_inspection_year: Optional[int] = None,
    ) -> "RBIAssessment":
        """
        Convenience constructor from condition-monitoring data.

        Derives damage_factor from remaining-life fraction and time since
        last inspection.  Consequence category defaults to "C".
        """
        margin = wall_mm - min_wall_mm
        fraction_consumed = 1.0 - (margin / wall_mm) if wall_mm > 0 else 1.0
        fraction_consumed = max(0.0, min(1.0, fraction_consumed))

        # Damage factor: scale 1–100 based on fraction consumed and age
        df_base = 1.0 + fraction_consumed * 50.0
        # Boost if no recent inspection
        if last_inspection_year is None:
            years_since = years_in_service
        else:
            years_since = max(0, 2026 - last_inspection_year)
        age_factor = min(2.0, 1.0 + years_since / 20.0)
        damage_factor = round(df_base * age_factor, 2)

        # Management factor: better if recently inspected
        management_factor = 0.9 if last_inspection_year and years_since <= 5 else 1.0

        return cls(
            equipment_tag=tag,
            failure_mechanism=mechanism,
            consequence_category="C",
            damage_factor=damage_factor,
            management_factor=management_factor,
            fluid_category="flammable_liquid",
            release_rate_kg_s=1.0,
            equipment_type="pressure_vessel",
        )


# ---------------------------------------------------------------------------
# Part 5: Inspection Planning Optimizer
# ---------------------------------------------------------------------------

def optimize_inspection_interval(
    wall_mm: float,
    min_wall_mm: float,
    corrosion_rate_mean: float,
    corrosion_rate_std: float,
    nde_method: str = "UT_manual",
    target_pof: float = 0.01,
    planning_horizon_years: int = 20,
    n_samples: int = 5000,
) -> dict:
    """
    Find the optimal inspection interval using Monte Carlo simulation.

    Simulates corrosion-rate uncertainty over time with a lognormal rate
    distribution.  Identifies the year at which P(wall < min_wall) first
    crosses target_pof, then builds a recurring inspection schedule.

    Parameters
    ----------
    wall_mm               : current wall thickness (mm)
    min_wall_mm           : minimum allowable thickness (mm)
    corrosion_rate_mean   : mean corrosion rate (mm/yr)
    corrosion_rate_std    : standard deviation of corrosion rate (mm/yr)
    nde_method            : key into POD_CURVES
    target_pof            : maximum acceptable probability of failure (0-1)
    planning_horizon_years: number of years to plan ahead
    n_samples             : Monte Carlo sample size

    Returns
    -------
    dict with keys: first_inspection_years, recommended_interval_years,
    p_failure_at_interval, remaining_life_p10_years, remaining_life_p90_years,
    schedule, rationale
    """
    margin = wall_mm - min_wall_mm
    if margin <= 0.0:
        raise ValueError("wall_mm must be greater than min_wall_mm")
    if corrosion_rate_mean <= 0.0:
        raise ValueError("corrosion_rate_mean must be positive")

    rng = np.random.default_rng(42)

    # --- 1. Sample lognormal corrosion rates ---
    cv2     = (corrosion_rate_std / corrosion_rate_mean) ** 2
    mu_r    = math.log(corrosion_rate_mean) - 0.5 * math.log(1.0 + cv2)
    sig_r   = math.sqrt(math.log(1.0 + cv2))
    rates   = rng.lognormal(mu_r, sig_r, n_samples)   # (n_samples,)

    # --- 2. Time to reach min_wall for each sample ---
    time_to_fail = margin / rates    # (n_samples,)

    # Remaining-life quantiles (unconditional)
    rl_p10 = float(np.percentile(time_to_fail, 10))
    rl_p90 = float(np.percentile(time_to_fail, 90))
    rl_p50 = float(np.percentile(time_to_fail, 50))

    # --- 3. Find year when P(T < t) crosses target_pof ---
    # P(T < t) = fraction of samples with time_to_fail < t
    t_horizon = min(float(rl_p90) * 1.5, planning_horizon_years * 2.0)
    t_grid    = np.linspace(0.1, t_horizon, 500)
    pof_curve = np.array([float(np.mean(time_to_fail < t)) for t in t_grid])

    first_inspection = None
    for i, t_val in enumerate(t_grid):
        if pof_curve[i] >= target_pof:
            first_inspection = float(t_val)
            pof_at_interval  = float(pof_curve[i])
            break

    if first_inspection is None:
        # PoF never crosses threshold in the grid — use p50 as a conservative estimate
        first_inspection = rl_p50 * 0.5
        pof_at_interval  = float(np.mean(time_to_fail < first_inspection))

    # Apply 10 % safety margin and enforce a reasonable minimum
    first_inspection = max(0.5, first_inspection * 0.90)

    # --- 4. Recommend recurring interval ---
    # After a "no find" inspection the posterior rate is lower; we approximate
    # the updated interval by computing how much longer until PoF re-crosses
    # the threshold from the post-inspection state.
    # Simple heuristic: interval ≈ first_inspection × (1 - POD(a_min)) scaled
    pod_curve = POD_CURVES.get(nde_method, POD_CURVES["UT_manual"])
    pod_at_min = pod_curve.pod(margin)   # proxy: detection at current margin
    # Interval is shorter when PoD is better (we can detect problems earlier)
    interval_factor = max(0.5, 1.0 - 0.3 * pod_at_min)
    interval = round(max(1.0, first_inspection * interval_factor), 1)

    # --- 5. Build schedule ---
    schedule = []
    t = first_inspection
    while t <= planning_horizon_years:
        schedule.append({
            "year":   round(t, 1),
            "method": nde_method,
        })
        t += interval

    rationale = (
        f"Monte Carlo with {n_samples} lognormal rate samples "
        f"(mean={corrosion_rate_mean:.3f} mm/yr, std={corrosion_rate_std:.3f} mm/yr). "
        f"P(failure) crosses {target_pof*100:.1f}% at "
        f"{first_inspection/0.90:.1f} yr (before 10% margin). "
        f"Remaining life P10={rl_p10:.1f} yr, P50={rl_p50:.1f} yr, P90={rl_p90:.1f} yr. "
        f"NDE method: {nde_method} (POD at current margin={pod_at_min:.2f})."
    )

    return {
        "first_inspection_years":      round(first_inspection, 2),
        "recommended_interval_years":  interval,
        "p_failure_at_interval":       round(pof_at_interval, 4),
        "remaining_life_p10_years":    round(rl_p10, 2),
        "remaining_life_p50_years":    round(rl_p50, 2),
        "remaining_life_p90_years":    round(rl_p90, 2),
        "schedule":                    schedule,
        "rationale":                   rationale,
    }
