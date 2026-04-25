"""
Physics-Informed Neural Network (PINN) for creep strain prediction.
Implements Norton-Bailey creep law: epsilon = B * sigma^n * t^m * exp(-Q/RT)
Uses a simple numpy MLP trained on synthetic data from the physics model.
"""
from __future__ import annotations
import math, numpy as np
from dataclasses import dataclass, field
from typing import Optional

# Norton-Bailey parameters for 5 alloys
NORTON_BAILEY = {
    "P22":   {"B": 4.4e-22, "n": 5.1, "m": 0.33, "Q_kJ": 290, "T_range": (450, 620), "sigma_range": (40, 180)},
    "P91":   {"B": 1.8e-25, "n": 6.2, "m": 0.35, "Q_kJ": 310, "T_range": (500, 650), "sigma_range": (40, 160)},
    "P92":   {"B": 9.2e-27, "n": 6.8, "m": 0.36, "Q_kJ": 315, "T_range": (520, 660), "sigma_range": (40, 150)},
    "304SS": {"B": 5.1e-20, "n": 4.8, "m": 0.31, "Q_kJ": 280, "T_range": (500, 750), "sigma_range": (30, 150)},
    "IN617": {"B": 2.3e-28, "n": 7.1, "m": 0.38, "Q_kJ": 345, "T_range": (700, 950), "sigma_range": (20, 120)},
}

R_GAS = 8.314e-3  # kJ/(mol·K)


def norton_bailey_strain(t_hours: float, temp_c: float, stress_mpa: float, alloy: str) -> float:
    """Compute creep strain via Norton-Bailey power law."""
    p = NORTON_BAILEY[alloy]
    T_K = temp_c + 273.15
    return p["B"] * (stress_mpa ** p["n"]) * (t_hours ** p["m"]) * math.exp(-p["Q_kJ"] / (R_GAS * T_K))


class MLP:
    """3-layer MLP: (n_in) -> (32) -> (32) -> (1) with tanh activations."""

    def __init__(self, n_in: int = 3):
        np.random.seed(42)
        self.W1 = np.random.randn(n_in, 32) * np.sqrt(2.0 / (n_in + 32))
        self.b1 = np.zeros(32)
        self.W2 = np.random.randn(32, 32) * np.sqrt(2.0 / 64)
        self.b2 = np.zeros(32)
        self.W3 = np.random.randn(32, 1) * np.sqrt(2.0 / 33)
        self.b3 = np.zeros(1)

    def forward(self, X: np.ndarray):
        """Returns output and cache (X, z1, a1, z2, a2, z3)."""
        z1 = X @ self.W1 + self.b1
        a1 = np.tanh(z1)
        z2 = a1 @ self.W2 + self.b2
        a2 = np.tanh(z2)
        z3 = a2 @ self.W3 + self.b3
        return z3, (X, z1, a1, z2, a2, z3)

    def backward(self, cache, y_true: np.ndarray, lr: float = 0.001) -> float:
        """Backprop with MSE loss. Returns loss value."""
        X, z1, a1, z2, a2, z3 = cache
        N = X.shape[0]
        loss = float(np.mean((z3 - y_true) ** 2))

        dz3 = 2.0 * (z3 - y_true) / N          # (N,1)
        self.W3 -= lr * (a2.T @ dz3)
        self.b3 -= lr * dz3.sum(axis=0)

        da2 = dz3 @ self.W3.T                   # (N,32)
        dz2 = da2 * (1.0 - a2 ** 2)             # tanh derivative
        self.W2 -= lr * (a1.T @ dz2)
        self.b2 -= lr * dz2.sum(axis=0)

        da1 = dz2 @ self.W2.T
        dz1 = da1 * (1.0 - a1 ** 2)
        self.W1 -= lr * (X.T @ dz1)
        self.b1 -= lr * dz1.sum(axis=0)

        return loss

    def predict(self, X: np.ndarray) -> np.ndarray:
        out, _ = self.forward(X)
        return out.flatten()


@dataclass
class PINNCreepModel:
    alloy: str = "P91"
    mlp: MLP = field(default_factory=MLP)
    trained: bool = False
    _X_mean: np.ndarray = field(default_factory=lambda: np.zeros(3))
    _X_std: np.ndarray = field(default_factory=lambda: np.ones(3))
    _y_mean: float = 0.0
    _y_std: float = 1.0

    def _generate_data(self, n: int = 400) -> tuple:
        p = NORTON_BAILEY[self.alloy]
        rng = np.random.default_rng(42)
        temps = rng.uniform(p["T_range"][0], p["T_range"][1], n)
        stresses = rng.uniform(p["sigma_range"][0], p["sigma_range"][1], n)
        times = np.exp(rng.uniform(np.log(10), np.log(100000), n))  # log-uniform 10 to 1e5 hr

        strains = np.array([
            norton_bailey_strain(float(times[i]), float(temps[i]), float(stresses[i]), self.alloy)
            for i in range(n)
        ])

        X = np.column_stack([temps, stresses, np.log10(times)])
        y = np.log10(np.maximum(strains, 1e-100))  # log-space for stability
        return X, y

    def train(self, epochs: int = 500) -> list:
        """Train on synthetic Norton-Bailey data. Returns loss history."""
        X, y = self._generate_data(400)

        # Normalize
        self._X_mean = X.mean(axis=0)
        self._X_std = X.std(axis=0) + 1e-9
        self._y_mean = float(y.mean())
        self._y_std = float(y.std()) + 1e-9

        Xn = (X - self._X_mean) / self._X_std
        yn = ((y - self._y_mean) / self._y_std).reshape(-1, 1)

        self.mlp = MLP(n_in=3)
        losses = []
        lr = 0.005

        for ep in range(epochs):
            # Mini-batch SGD, batch_size=64
            idx = np.random.permutation(len(Xn))
            batch_losses = []
            for start in range(0, len(Xn), 64):
                bi = idx[start:start + 64]
                out, cache = self.mlp.forward(Xn[bi])
                loss = self.mlp.backward(cache, yn[bi], lr=lr)
                batch_losses.append(loss)
            if ep % 50 == 0:
                losses.append(float(np.mean(batch_losses)))
            # LR decay
            if ep == 300:
                lr *= 0.3

        self.trained = True
        return losses

    def _predict_strain(self, temp_c: float, stress_mpa: float, t_hours: float) -> float:
        """Predict single creep strain via PINN."""
        if not self.trained:
            self.train()
        X = np.array([[temp_c, stress_mpa, math.log10(max(t_hours, 0.001))]])
        Xn = (X - self._X_mean) / self._X_std
        yn = self.mlp.predict(Xn)[0]
        log_strain = yn * self._y_std + self._y_mean
        return max(10 ** log_strain, 0.0)

    def predict_strain_curve(self, temp_c: float, stress_mpa: float, times_hours: list) -> dict:
        """Predict creep strain vs time curve. Compare PINN vs Norton-Bailey."""
        if not self.trained:
            self.train()
        strains_pinn = [self._predict_strain(temp_c, stress_mpa, t) for t in times_hours]
        strains_norton = [norton_bailey_strain(t, temp_c, stress_mpa, self.alloy) for t in times_hours]

        # R² between log strains
        log_p = np.log10(np.maximum(strains_pinn, 1e-100))
        log_n = np.log10(np.maximum(strains_norton, 1e-100))
        ss_res = np.sum((log_p - log_n) ** 2)
        ss_tot = np.sum((log_n - log_n.mean()) ** 2)
        r2 = float(1.0 - ss_res / (ss_tot + 1e-12))

        return {
            "alloy": self.alloy,
            "temp_c": temp_c,
            "stress_mpa": stress_mpa,
            "times_hours": list(times_hours),
            "strains_pinn": [float(s) for s in strains_pinn],
            "strains_norton": [float(s) for s in strains_norton],
            "r2": round(r2, 4),
        }

    def predict_rupture_life(self, temp_c: float, stress_mpa: float, failure_strain: float = 0.02) -> dict:
        """Find rupture life by bisection: find t where strain = failure_strain."""
        p = NORTON_BAILEY[self.alloy]
        T_K = temp_c + 273.15

        # Norton-Bailey analytical rupture life
        try:
            exp_factor = math.exp(-p["Q_kJ"] / (R_GAS * T_K))
            t_norton = (failure_strain / (p["B"] * stress_mpa ** p["n"] * exp_factor)) ** (1.0 / p["m"])
        except Exception:
            t_norton = float('nan')

        # PINN rupture life by bisection
        if not self.trained:
            self.train()

        lo, hi = 1.0, 1e7
        for _ in range(50):
            mid = math.sqrt(lo * hi)
            s = self._predict_strain(temp_c, stress_mpa, mid)
            if s < failure_strain:
                lo = mid
            else:
                hi = mid
            if hi / lo < 1.01:
                break
        t_pinn = math.sqrt(lo * hi)

        return {
            "alloy": self.alloy,
            "temp_c": temp_c,
            "stress_mpa": stress_mpa,
            "failure_strain": failure_strain,
            "rupture_hours_pinn": round(t_pinn, 1),
            "rupture_hours_norton": round(t_norton, 1) if not math.isnan(t_norton) else None,
            "agreement_pct": round(abs(t_pinn - t_norton) / t_norton * 100, 1) if not math.isnan(t_norton) else None,
        }
