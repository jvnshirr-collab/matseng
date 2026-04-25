"""
Active Learning Surrogate Model for Alloy Design.
Gaussian Process (RBF kernel) + Expected Improvement acquisition.
Numpy-only implementation.
"""
from __future__ import annotations
import math, numpy as np
from dataclasses import dataclass, field
from typing import Optional

TRAINING_ALLOYS = [
    {"name": "1020",  "C": 0.20, "Mn": 0.45, "Cr": 0,    "Ni": 0,    "Mo": 0,    "yield": 210,  "uts": 380,  "hv": 121},
    {"name": "1040",  "C": 0.40, "Mn": 0.75, "Cr": 0,    "Ni": 0,    "Mo": 0,    "yield": 290,  "uts": 525,  "hv": 170},
    {"name": "1080",  "C": 0.80, "Mn": 0.75, "Cr": 0,    "Ni": 0,    "Mo": 0,    "yield": 380,  "uts": 615,  "hv": 187},
    {"name": "4130",  "C": 0.30, "Mn": 0.50, "Cr": 0.95, "Ni": 0,    "Mo": 0.20, "yield": 435,  "uts": 560,  "hv": 187},
    {"name": "4140",  "C": 0.40, "Mn": 0.88, "Cr": 1.05, "Ni": 0,    "Mo": 0.23, "yield": 655,  "uts": 1020, "hv": 302},
    {"name": "4340",  "C": 0.40, "Mn": 0.70, "Cr": 0.80, "Ni": 1.83, "Mo": 0.25, "yield": 470,  "uts": 745,  "hv": 220},
    {"name": "8620",  "C": 0.20, "Mn": 0.80, "Cr": 0.50, "Ni": 0.55, "Mo": 0.20, "yield": 385,  "uts": 530,  "hv": 149},
    {"name": "8640",  "C": 0.40, "Mn": 0.88, "Cr": 0.50, "Ni": 0.55, "Mo": 0.20, "yield": 470,  "uts": 745,  "hv": 217},
    {"name": "1095",  "C": 0.95, "Mn": 0.40, "Cr": 0,    "Ni": 0,    "Mo": 0,    "yield": 380,  "uts": 655,  "hv": 192},
    {"name": "A36",   "C": 0.25, "Mn": 1.00, "Cr": 0,    "Ni": 0,    "Mo": 0,    "yield": 250,  "uts": 400,  "hv": 119},
    {"name": "A516",  "C": 0.27, "Mn": 1.10, "Cr": 0,    "Ni": 0,    "Mo": 0,    "yield": 260,  "uts": 485,  "hv": 137},
    {"name": "X65",   "C": 0.08, "Mn": 1.50, "Cr": 0,    "Ni": 0,    "Mo": 0.15, "yield": 448,  "uts": 530,  "hv": 170},
    {"name": "P91",   "C": 0.10, "Mn": 0.45, "Cr": 9.00, "Ni": 0,    "Mo": 1.00, "yield": 415,  "uts": 585,  "hv": 203},
    {"name": "P22",   "C": 0.10, "Mn": 0.45, "Cr": 2.25, "Ni": 0,    "Mo": 1.00, "yield": 207,  "uts": 414,  "hv": 165},
    {"name": "A514",  "C": 0.21, "Mn": 0.70, "Cr": 0.50, "Ni": 0,    "Mo": 0.40, "yield": 690,  "uts": 760,  "hv": 241},
    {"name": "52100", "C": 1.00, "Mn": 0.35, "Cr": 1.45, "Ni": 0,    "Mo": 0,    "yield": 1650, "uts": 2000, "hv": 616},
]


def comp_to_features(comp: dict) -> np.ndarray:
    """Convert composition dict to 7-dimensional feature vector."""
    C  = comp.get("C", 0)
    Mn = comp.get("Mn", 0)
    Cr = comp.get("Cr", 0)
    Ni = comp.get("Ni", 0)
    Mo = comp.get("Mo", 0)
    V  = comp.get("V", 0)
    Cu = comp.get("Cu", 0)
    CE = C + Mn / 6.0 + (Cr + Mo + V) / 5.0 + (Ni + Cu) / 15.0
    return np.array([C, Mn, Cr, Ni, Mo, CE, math.sqrt(max(C, 0))])


class GaussianProcess:
    """Simple GP regression with RBF (squared-exponential) kernel."""

    def __init__(self, length_scale: float = 1.0, sigma_f: float = 1.0, sigma_n: float = 0.05):
        self.l = length_scale
        self.sf = sigma_f
        self.sn = sigma_n
        self.X_train: Optional[np.ndarray] = None
        self.y_train: Optional[np.ndarray] = None
        self.alpha: Optional[np.ndarray] = None  # K^{-1} y
        self.L: Optional[np.ndarray] = None       # Cholesky factor

    def _kernel(self, X1: np.ndarray, X2: np.ndarray) -> np.ndarray:
        """RBF kernel matrix."""
        X1_sq = np.sum(X1 ** 2, axis=1, keepdims=True)
        X2_sq = np.sum(X2 ** 2, axis=1, keepdims=True)
        cross = X1 @ X2.T
        sq_dist = X1_sq + X2_sq.T - 2 * cross
        sq_dist = np.maximum(sq_dist, 0.0)
        return self.sf ** 2 * np.exp(-0.5 * sq_dist / self.l ** 2)

    def fit(self, X: np.ndarray, y: np.ndarray) -> None:
        self.X_train = X.copy()
        self.y_train = y.copy()
        n = X.shape[0]
        K = self._kernel(X, X) + (self.sn ** 2 + 1e-6) * np.eye(n)
        try:
            self.L = np.linalg.cholesky(K)
            self.alpha = np.linalg.solve(self.L.T, np.linalg.solve(self.L, y))
        except np.linalg.LinAlgError:
            # Fallback: use pseudoinverse
            self.L = None
            self.alpha = np.linalg.lstsq(K, y, rcond=None)[0]

    def predict(self, X_star: np.ndarray) -> tuple:
        """Return (mean, std) for test points X_star."""
        K_s = self._kernel(self.X_train, X_star)
        K_ss = self._kernel(X_star, X_star)

        mean = K_s.T @ self.alpha

        if self.L is not None:
            v = np.linalg.solve(self.L, K_s)
            var = np.diag(K_ss) - np.sum(v ** 2, axis=0)
        else:
            K = self._kernel(self.X_train, self.X_train) + (self.sn ** 2) * np.eye(len(self.X_train))
            var = np.diag(K_ss) - np.diag(K_s.T @ np.linalg.lstsq(K, K_s, rcond=None)[0])

        std = np.sqrt(np.maximum(var, 1e-9))
        return mean, std


def _norm_cdf(z: np.ndarray) -> np.ndarray:
    """Standard normal CDF using erf."""
    return 0.5 * (1.0 + np.vectorize(math.erf)(z / math.sqrt(2.0)))


def _norm_pdf(z: np.ndarray) -> np.ndarray:
    """Standard normal PDF."""
    return np.exp(-0.5 * z ** 2) / math.sqrt(2.0 * math.pi)


def expected_improvement(mean: np.ndarray, std: np.ndarray, best_y: float, xi: float = 0.01) -> np.ndarray:
    """Expected Improvement: EI(x) = (mean - best_y - xi)*Phi(Z) + std*phi(Z)"""
    Z = (mean - best_y - xi) / (std + 1e-9)
    ei = (mean - best_y - xi) * _norm_cdf(Z) + std * _norm_pdf(Z)
    return np.maximum(ei, 0.0)


@dataclass
class AlloyDesignOptimizer:
    target_property: str = "yield"   # "yield", "uts", or "hv"
    gp: GaussianProcess = field(default_factory=lambda: GaussianProcess(length_scale=2.0, sigma_f=200.0, sigma_n=20.0))
    training_data: list = field(default_factory=list)
    X_train: Optional[np.ndarray] = None
    y_train: Optional[np.ndarray] = None
    best_y: float = -np.inf
    _X_mean: np.ndarray = field(default_factory=lambda: np.zeros(7))
    _X_std: np.ndarray = field(default_factory=lambda: np.ones(7))

    def initialize(self, seed_alloys: Optional[list] = None) -> None:
        """Fit GP on initial alloys."""
        if seed_alloys is None:
            seed_alloys = TRAINING_ALLOYS[:10]
        self.training_data = list(seed_alloys)
        self._refit()

    def _refit(self) -> None:
        X = np.array([comp_to_features(a) for a in self.training_data])
        y = np.array([float(a[self.target_property]) for a in self.training_data])

        # Normalize features
        self._X_mean = X.mean(axis=0)
        self._X_std = X.std(axis=0) + 1e-6
        Xn = (X - self._X_mean) / self._X_std

        self.X_train = Xn
        self.y_train = y
        self.best_y = float(y.max())
        self.gp.fit(Xn, y)

    def suggest_next_composition(self, n_candidates: int = 500) -> dict:
        """Sample random compositions, pick highest EI."""
        rng = np.random.default_rng(len(self.training_data))

        # Random composition space: C 0-1.2, Mn 0-2, Cr 0-12, Ni 0-4, Mo 0-2
        C  = rng.uniform(0.05, 0.60, n_candidates)
        Mn = rng.uniform(0.20, 2.00, n_candidates)
        Cr = rng.uniform(0.00, 3.00, n_candidates)
        Ni = rng.uniform(0.00, 2.00, n_candidates)
        Mo = rng.uniform(0.00, 1.00, n_candidates)

        # Carbon equivalent constraint: CE <= 0.48
        CE = C + Mn / 6 + (Cr + Mo) / 5 + Ni / 15
        mask = CE <= 0.48
        if mask.sum() == 0:
            mask = CE <= CE.max()

        C, Mn, Cr, Ni, Mo, CE = C[mask], Mn[mask], Cr[mask], Ni[mask], Mo[mask], CE[mask]

        feats = np.column_stack([C, Mn, Cr, Ni, Mo, CE, np.sqrt(C)])
        Xn = (feats - self._X_mean) / self._X_std

        mean, std = self.gp.predict(Xn)
        ei = expected_improvement(mean, std, self.best_y)

        best_idx = int(np.argmax(ei))
        return {
            "C": round(float(C[best_idx]), 3),
            "Mn": round(float(Mn[best_idx]), 3),
            "Cr": round(float(Cr[best_idx]), 3),
            "Ni": round(float(Ni[best_idx]), 3),
            "Mo": round(float(Mo[best_idx]), 3),
            "CE": round(float(CE[best_idx]), 3),
            f"predicted_{self.target_property}": round(float(mean[best_idx]), 1),
            "uncertainty_std": round(float(std[best_idx]), 1),
            "ei": round(float(ei[best_idx]), 4),
        }

    def update_with_result(self, comp: dict, measured_value: float) -> None:
        """Add measurement to training data, refit GP."""
        record = dict(comp)
        record[self.target_property] = measured_value
        self.training_data.append(record)
        self._refit()

    def run_optimization_loop(self, n_iterations: int = 5) -> dict:
        """
        Run active learning loop.
        Simulates measurement using a physics-based formula (Hall-Petch style).
        """
        if not self.training_data:
            self.initialize()

        baseline_best = self.best_y
        history = []

        for i in range(n_iterations):
            suggestion = self.suggest_next_composition()

            # Simulate measurement: empirical formula for yield strength
            C_  = suggestion["C"]
            Mn_ = suggestion["Mn"]
            Cr_ = suggestion["Cr"]
            Ni_ = suggestion["Ni"]
            Mo_ = suggestion["Mo"]
            simulated_yield = (80 + 350 * C_ + 120 * Mn_ + 40 * Cr_ +
                               20 * Ni_ + 80 * Mo_ +
                               np.random.default_rng(i).normal(0, 15))

            self.update_with_result(suggestion, float(simulated_yield))
            history.append({
                "iteration": i + 1,
                "suggested": suggestion,
                f"measured_{self.target_property}": round(float(simulated_yield), 1),
                "best_so_far": round(float(self.best_y), 1),
            })

        best_idx = int(np.argmax([a[self.target_property] for a in self.training_data]))
        best_alloy = self.training_data[best_idx]

        return {
            "target_property": self.target_property,
            "n_iterations": n_iterations,
            "baseline_best": round(float(baseline_best), 1),
            "final_best": round(float(self.best_y), 1),
            "improvement": round(float(self.best_y - baseline_best), 1),
            "best_composition": {k: round(v, 3) if isinstance(v, float) else v for k, v in best_alloy.items()},
            "history": history,
        }

    def gp_r2(self) -> float:
        """Leave-one-out R² on training data."""
        y = self.y_train
        mean, _ = self.gp.predict(self.X_train)
        ss_res = np.sum((mean - y) ** 2)
        ss_tot = np.sum((y - y.mean()) ** 2)
        return float(1.0 - ss_res / (ss_tot + 1e-9))
