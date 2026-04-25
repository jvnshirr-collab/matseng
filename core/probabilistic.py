"""
Probabilistic reliability: Monte Carlo, FORM (Hasofer-Lind), POD curves, RBI.
"""
from __future__ import annotations
import math
import random
from dataclasses import dataclass

from core.exceptions import InvalidInputError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class StochasticVariable:
    name: str
    mean: float
    std: float
    distribution: str = "normal"  # normal, lognormal, weibull


@dataclass
class MonteCarloResult:
    probability_of_failure: float
    reliability_index: float
    num_simulations: int
    num_failures: int
    mean_safety_factor: float


@dataclass
class FORMResult:
    reliability_index: float
    probability_of_failure: float
    design_point: dict[str, float]
    sensitivity_factors: dict[str, float]


@dataclass
class PODCurve:
    method: str
    a_50: float   # crack size for 50% detection (mm)
    a_90: float   # crack size for 90% detection (mm)
    a_9095: float # crack size for 90/95 detection (mm)

    def pod_at(self, crack_mm: float) -> float:
        """Log-logistic POD model: POD = 1/(1 + exp(-b*(ln(a) - ln(a50))))"""
        if crack_mm <= 0:
            return 0.0
        b = math.log(9) / (math.log(self.a_90) - math.log(self.a_50))
        return 1.0 / (1 + math.exp(-b * (math.log(crack_mm) - math.log(self.a_50))))


@dataclass
class RBIResult:
    consequence_category: str   # A, B, C, D, E
    likelihood_category: int    # 1-5
    risk_level: str             # Low, Medium, High, Very High
    recommended_interval_yr: float
    inspection_scope: str


# POD curves for common NDE methods
POD_CURVES: dict[str, PODCurve] = {
    "UT_manual":   PODCurve("UT Manual", a_50=3.0, a_90=8.0, a_9095=12.0),
    "UT_TOFD":     PODCurve("UT TOFD", a_50=1.5, a_90=4.0, a_9095=6.0),
    "UT_phased":   PODCurve("UT Phased Array", a_50=1.0, a_90=3.0, a_9095=4.5),
    "RT_film":     PODCurve("Radiography (Film)", a_50=2.0, a_90=6.0, a_9095=10.0),
    "RT_digital":  PODCurve("Digital Radiography", a_50=1.5, a_90=4.5, a_9095=7.0),
    "MT":          PODCurve("Magnetic Particle Testing", a_50=0.5, a_90=2.0, a_9095=3.5),
    "PT":          PODCurve("Penetrant Testing", a_50=1.0, a_90=3.0, a_9095=5.0),
    "ACFM":        PODCurve("ACFM", a_50=2.0, a_90=5.0, a_9095=8.0),
    "EC":          PODCurve("Eddy Current", a_50=0.8, a_90=2.5, a_9095=4.0),
    "AE":          PODCurve("Acoustic Emission", a_50=5.0, a_90=15.0, a_9095=25.0),
}


def monte_carlo_reliability(
    variables: list[StochasticVariable],
    limit_state_func,
    n_simulations: int = 100_000,
    seed: int = 42,
) -> MonteCarloResult:
    """
    Monte Carlo simulation for structural reliability.
    limit_state_func(values: dict[str, float]) -> float
    failure when g(X) < 0
    """
    if n_simulations < 100:
        raise InvalidInputError("Need at least 100 simulations")

    rng = random.Random(seed)
    n_fail = 0
    sf_sum = 0.0

    for _ in range(n_simulations):
        values = {}
        for var in variables:
            if var.distribution == "normal":
                values[var.name] = rng.gauss(var.mean, var.std)
            elif var.distribution == "lognormal":
                sigma_ln = math.sqrt(math.log(1 + (var.std / var.mean) ** 2))
                mu_ln = math.log(var.mean) - sigma_ln ** 2 / 2
                values[var.name] = math.exp(rng.gauss(mu_ln, sigma_ln))
            else:
                values[var.name] = rng.gauss(var.mean, var.std)

        g = limit_state_func(values)
        if g < 0:
            n_fail += 1
        sf_sum += max(0, g + 1)  # rough safety factor proxy

    pf = n_fail / n_simulations
    beta = -_norm_inv(pf) if 0 < pf < 1 else (6.0 if pf == 0 else 0.0)

    return MonteCarloResult(
        probability_of_failure=round(pf, 8),
        reliability_index=round(beta, 4),
        num_simulations=n_simulations,
        num_failures=n_fail,
        mean_safety_factor=round(sf_sum / n_simulations, 4))


def form_reliability(
    variables: list[StochasticVariable],
    limit_state_func,
    max_iter: int = 50,
    tol: float = 1e-4,
) -> FORMResult:
    """
    First-Order Reliability Method (FORM) using Hasofer-Lind.
    Simplified: uses central-difference gradient in standard normal space.
    """
    n = len(variables)
    u = [0.0] * n  # start at origin in standard normal space

    for iteration in range(max_iter):
        # Map u -> x
        x = {}
        for i, var in enumerate(variables):
            x[var.name] = var.mean + u[i] * var.std

        g = limit_state_func(x)

        # Gradient by central differences
        grad = []
        h = 1e-4
        for i, var in enumerate(variables):
            u_p, u_m = list(u), list(u)
            u_p[i] += h
            u_m[i] -= h
            x_p = {v.name: v.mean + u_p[j] * v.std for j, v in enumerate(variables)}
            x_m = {v.name: v.mean + u_m[j] * v.std for j, v in enumerate(variables)}
            grad.append((limit_state_func(x_p) - limit_state_func(x_m)) / (2 * h))

        grad_norm = math.sqrt(sum(gi ** 2 for gi in grad))
        if grad_norm < 1e-12:
            break
        alpha = [-gi / grad_norm for gi in grad]

        beta = sum(ui ** 2 for ui in u) ** 0.5
        u_new = [alpha[i] * (beta - g / grad_norm) for i in range(n)]

        if max(abs(u_new[i] - u[i]) for i in range(n)) < tol:
            u = u_new
            break
        u = u_new

    beta = sum(ui ** 2 for ui in u) ** 0.5
    pf = _norm_cdf(-beta)

    design_point = {var.name: round(var.mean + u[i] * var.std, 4)
                    for i, var in enumerate(variables)}
    sensitivities = {var.name: round(-u[i] / beta, 4) if beta > 0 else 0.0
                     for i, var in enumerate(variables)}

    return FORMResult(
        reliability_index=round(beta, 4),
        probability_of_failure=round(pf, 10),
        design_point=design_point,
        sensitivity_factors=sensitivities)


def rbi_assessment(
    consequence_area_m2: float,
    damage_rate_mm_yr: float,
    remaining_life_yr: float,
    fluid_toxicity: str = "low",
    inspection_effectiveness: str = "fairly_effective",
) -> RBIResult:
    """Simplified API 581 Risk-Based Inspection assessment."""
    # Consequence category
    if consequence_area_m2 < 10:
        con_cat = "A"
    elif consequence_area_m2 < 100:
        con_cat = "B"
    elif consequence_area_m2 < 500:
        con_cat = "C"
    elif consequence_area_m2 < 2000:
        con_cat = "D"
    else:
        con_cat = "E"
    if fluid_toxicity == "high":
        con_cat = chr(min(ord(con_cat) + 1, ord("E")))

    # Likelihood category
    if remaining_life_yr > 20:
        lik = 1
    elif remaining_life_yr > 10:
        lik = 2
    elif remaining_life_yr > 5:
        lik = 3
    elif remaining_life_yr > 2:
        lik = 4
    else:
        lik = 5

    # Risk matrix
    risk_score = lik * (ord(con_cat) - ord("A") + 1)
    if risk_score <= 4:
        risk = "Low"
        interval = min(10.0, remaining_life_yr / 2)
    elif risk_score <= 10:
        risk = "Medium"
        interval = min(5.0, remaining_life_yr / 3)
    elif risk_score <= 16:
        risk = "High"
        interval = min(2.0, remaining_life_yr / 4)
    else:
        risk = "Very High"
        interval = min(1.0, remaining_life_yr / 5)

    scope = {
        "Low": "External visual + spot UT",
        "Medium": "UT scanning grid + external visual",
        "High": "Full UT mapping + MT/PT of welds",
        "Very High": "Comprehensive inspection: UT mapping, MT/PT, possible TOFD",
    }[risk]

    return RBIResult(
        consequence_category=con_cat, likelihood_category=lik,
        risk_level=risk, recommended_interval_yr=round(interval, 1),
        inspection_scope=scope)


def _norm_cdf(x: float) -> float:
    """Standard normal CDF approximation (Abramowitz & Stegun)."""
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def _norm_inv(p: float) -> float:
    """Inverse standard normal CDF (rational approximation)."""
    if p <= 0:
        return -6.0
    if p >= 1:
        return 6.0
    if p == 0.5:
        return 0.0
    if p > 0.5:
        return -_norm_inv(1 - p)
    t = math.sqrt(-2 * math.log(p))
    c0, c1, c2 = 2.515517, 0.802853, 0.010328
    d1, d2, d3 = 1.432788, 0.189269, 0.001308
    return -(t - (c0 + c1 * t + c2 * t ** 2) / (1 + d1 * t + d2 * t ** 2 + d3 * t ** 3))
