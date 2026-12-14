import numpy as np
import pandas as pd
from src import config
from src.evaluation import backtest, leaderboard
from src.models.baselines import Naive, SeasonalNaive


def _panel(n=120, n_series=3):
    ds = pd.date_range("2024-01-01", periods=n, freq="W-MON")
    rng = np.random.default_rng(0)
    parts = [pd.DataFrame({"unique_id": f"s{i}", "ds": ds, "y": rng.poisson(5, n).astype(float)})
             for i in range(n_series)]
    # chuỗi bắt đầu muộn
    late = pd.DataFrame({"unique_id": "late", "ds": ds[-10:], "y": 1.0})
    return pd.concat(parts + [late], ignore_index=True)


class Spy:
    name = "Spy"

    def __init__(self):
        self.cuts = []

    def forecast(self, train, h):
        self.cuts.append(train["ds"].max())
        return Naive().forecast(train, h)


def test_cutoffs():
    p = _panel()
    cuts = backtest.make_cutoffs(p, 13, 8, 4)
    assert len(cuts) == 8
    assert cuts[-1] + 13 * pd.Timedelta(weeks=1) <= p["ds"].max()
    assert np.all(np.diff(cuts) == pd.Timedelta(weeks=4))


def test_no_leak_and_horizon():
    p = _panel()
    spy = Spy()
    cv = backtest.run_backtest(p, [spy, SeasonalNaive()], verbose=False)
    cuts = backtest.make_cutoffs(p)
    assert spy.cuts == cuts  # train.ds.max() <= cutoff, và = cutoff (panel đầy đủ)
    assert (cv["ds"] > cv["cutoff"]).all()
    assert set(cv["horizon"]) == set(range(1, 14))
    assert "late" not in set(cv.loc[cv["cutoff"] == cuts[0], "unique_id"])
    assert set(cv["model"]) == {"Spy", "SeasonalNaive"}
    assert "covers_tet" in cv.attrs["cutoff_info"]


def test_leaderboard_buckets():
    p = _panel()
    cv = backtest.run_backtest(p, [Naive(), SeasonalNaive()], verbose=False)
    segs = pd.DataFrame({"unique_id": ["s0", "s1", "s2"], "segment": ["smooth", "smooth", "lumpy"],
                         "is_core": [True, False, True]})
    lb = leaderboard.leaderboard(cv, segs, p[p["ds"] <= cv["cutoff"].min()])
    assert set(lb["horizon_bucket"]) == {"all", *config.HORIZON_BUCKETS}
    assert {"all", "smooth", "lumpy", "core"} <= set(lb["segment"])
    assert {"wape", "bias_pct", "mase", "rmse", "n_series", "rank_wape"} <= set(lb.columns)
    assert lb["rank_wape"].min() == 1
    # không segments: chỉ 'all'
    assert set(leaderboard.leaderboard(cv)["segment"]) == {"all"}
