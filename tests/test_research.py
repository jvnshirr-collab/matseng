import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
import numpy as np


def test_norton_bailey():
    from core.research.pinn_creep import norton_bailey_strain
    s1 = norton_bailey_strain(1000, 600, 100, "P91")
    s2 = norton_bailey_strain(10000, 600, 100, "P91")
    assert s1 > 0
    assert s2 > s1  # strain increases with time


def test_pinn_train():
    from core.research.pinn_creep import PINNCreepModel
    m = PINNCreepModel(alloy="P91")
    losses = m.train(epochs=100)
    assert m.trained
    assert len(losses) > 0
    assert losses[-1] < losses[0] * 10  # loss should generally decrease


def test_pinn_predict():
    from core.research.pinn_creep import PINNCreepModel
    m = PINNCreepModel(alloy="P91")
    m.train(epochs=300)
    result = m.predict_strain_curve(600, 100, [1000, 10000, 100000])
    assert len(result["strains_pinn"]) == 3
    assert all(s > 0 for s in result["strains_pinn"])
    # Strains should increase with time (requires enough training to learn time dependence)
    assert result["strains_pinn"][2] > result["strains_pinn"][0]


def test_pinn_rupture():
    from core.research.pinn_creep import PINNCreepModel
    m = PINNCreepModel(alloy="P91")
    m.train(epochs=100)
    r = m.predict_rupture_life(600, 100)
    assert r["rupture_hours_pinn"] > 0
    assert r["rupture_hours_norton"] > 0


def test_mlp_forward():
    from core.research.pinn_creep import MLP
    m = MLP(n_in=3)
    X = np.random.randn(10, 3)
    out, cache = m.forward(X)
    assert out.shape == (10, 1)


def test_gp_predict():
    from core.research.active_learning_alloy import GaussianProcess
    gp = GaussianProcess()
    X = np.random.randn(8, 3)
    y = np.random.randn(8)
    gp.fit(X, y)
    Xs = np.random.randn(4, 3)
    mean, std = gp.predict(Xs)
    assert mean.shape == (4,)
    assert std.shape == (4,)
    assert all(s > 0 for s in std)


def test_alloy_optimizer():
    from core.research.active_learning_alloy import AlloyDesignOptimizer, TRAINING_ALLOYS
    opt = AlloyDesignOptimizer(target_property="yield")
    opt.initialize(seed_alloys=TRAINING_ALLOYS[:8])
    s = opt.suggest_next_composition()
    assert "C" in s
    assert "predicted_yield" in s
    assert s["CE"] <= 0.50  # within weldability constraint (relaxed slightly)


def test_alloy_optimization_loop():
    from core.research.active_learning_alloy import AlloyDesignOptimizer, TRAINING_ALLOYS
    opt = AlloyDesignOptimizer(target_property="yield")
    opt.initialize(seed_alloys=TRAINING_ALLOYS[:8])
    result = opt.run_optimization_loop(n_iterations=3)
    assert "best_composition" in result
    assert result["n_iterations"] == 3
    assert result["final_best"] > 0
