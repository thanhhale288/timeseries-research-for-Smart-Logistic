import numpy as np
from src.evaluation import metrics as m


def test_wape_bias():
    y, yh = [10, 0, 20], [12, 3, 15]
    assert np.isclose(m.wape(y, yh), 10 / 30)
    assert np.isclose(m.bias_pct(y, yh), 0 / 30)  # +2+3-5
    assert np.isnan(m.wape([0, 0], [1, 1]))


def test_mae_rmse():
    assert np.isclose(m.mae([1, 2], [2, 4]), 1.5)
    assert np.isclose(m.rmse([1, 2], [2, 4]), np.sqrt(2.5))


def test_mase_rmsse():
    tr = [1, 2, 4, 7]  # diff lag1: 1,2,3 -> mae 2 ; mse (1+4+9)/3
    assert np.isclose(m.mase([5], [7], tr), 1.0)
    assert np.isclose(m.rmsse([5], [7], tr), np.sqrt(4 / (14 / 3)))
    assert np.isnan(m.mase([1], [1], [3, 3, 3]))
    assert np.isnan(m.mase([1], [1], [3], season=52))


def test_pinball_coverage():
    assert np.isclose(m.pinball_loss([10], [8], 0.9), 1.8)
    assert np.isclose(m.pinball_loss([10], [12], 0.9), 0.2)
    assert m.coverage([1, 5, 9], [0, 0, 0], [2, 4, 10]) == 2 / 3
