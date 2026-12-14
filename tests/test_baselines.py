import numpy as np
import pandas as pd
from src.models.baselines import KhghAsForecast, Naive, SeasonalNaive, WindowAverage, Zero
import pytest


def _panel(vals, uid="a", start="2024-01-01"):
    ds = pd.date_range(start, periods=len(vals), freq="W-MON")
    return pd.DataFrame({"unique_id": uid, "ds": ds, "y": np.asarray(vals, float)})


def test_naive_window_zero():
    p = _panel([1, 2, 3, 4, 10])
    f = Naive().forecast(p, 3)
    assert list(f["yhat"]) == [10, 10, 10]
    assert f["ds"].iloc[0] == p["ds"].max() + pd.Timedelta(weeks=1)
    assert np.allclose(WindowAverage(4).forecast(p, 2)["yhat"], 4.75)
    assert np.allclose(Zero().forecast(p, 2)["yhat"], 0)


def test_seasonal_naive():
    y = np.arange(60, dtype=float)
    f = SeasonalNaive(52).forecast(_panel(y), 3)
    assert list(f["yhat"]) == [8, 9, 10]
    f2 = SeasonalNaive(52).forecast(_panel([1, 2, 5]), 2)  # fallback naive
    assert list(f2["yhat"]) == [5, 5]


def test_multi_series_and_speed():
    p = pd.concat([_panel(np.random.rand(100), str(i)) for i in range(300)])
    f = SeasonalNaive().forecast(p, 13)
    assert len(f) == 300 * 13 and (f["yhat"] >= 0).all()


def test_khgh_open():
    with pytest.raises(NotImplementedError, match="TODO"):
        KhghAsForecast().forecast(_panel([1, 2]), 2)
