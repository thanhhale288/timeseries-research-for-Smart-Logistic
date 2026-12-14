import numpy as np
import pandas as pd
import pytest

from src.evaluation import run_round
from src.models.registry import get_forecaster
from src.selection import holdout, select


def _panel(n_series=6, n_weeks=70):
    rng = np.random.default_rng(1)
    ds = pd.date_range("2025-01-06", periods=n_weeks, freq="W-MON")
    rows = []
    for i in range(n_series):
        y = rng.poisson(4 if i % 2 == 0 else 0.5, n_weeks).astype(float)
        rows.append(pd.DataFrame({"unique_id": f"s{i}", "ds": ds, "y": y}))
    return pd.concat(rows, ignore_index=True)


def _segs():
    return pd.DataFrame({"unique_id": [f"s{i}" for i in range(6)],
                         "segment": ["smooth"] * 3 + ["intermittent"] * 3, "is_core": [True] * 3 + [False] * 3})


def _cfg(panel):
    return {"name": "t_round", "h": 4, "n_windows": 2, "step": 2, "holdout_weeks": 4,
            "history_end": str(panel["ds"].max().date()), "stats_n_jobs": 1, "lgbm_n_jobs": 1,
            "model_params": {"lgbm_global": {"use_static": False, "n_estimators": 10}},
            "groups": [
                {"id": "b", "models": ["naive", "window_avg_4"], "scope": "all"},
                {"id": "a", "models": ["auto_ets"], "scope": {"segments": ["smooth"], "include_core": True}},
                {"id": "i", "models": ["croston_opt"], "scope": {"segments": ["intermittent"]}},
                {"id": "d", "models": ["lgbm_global"], "scope": "all"}],
            "skipped": {"track_c": "skipped: TODO(open)"}}


def test_registry_baselines():
    assert get_forecaster("window_avg_4").name == "WindowAverage_4"
    assert get_forecaster("naive").name == "Naive"
    assert get_forecaster("WindowAverage_13").name == "WindowAverage_13"   # tên trong cv
    with pytest.raises(KeyError):
        get_forecaster("khong_co")


def test_stats_forecaster_returns_levels_not_index():
    # hồi quy: statsforecast 2.x trả unique_id là cột; reset_index từng làm yhat thành số thứ tự dòng
    ds = pd.date_range("2025-01-06", periods=60, freq="W-MON")
    p = pd.DataFrame({"unique_id": "x", "ds": ds, "y": 1000.0 + np.arange(60) % 3})
    f = get_forecaster("auto_ets", n_jobs=1).forecast(p, 4)
    assert (f["yhat"] > 900).all()


def test_split_holdout_excludes_last_weeks():
    p = _panel()
    tr, ho, cut = run_round.split_holdout(p, p["ds"].max(), 4)
    assert tr["ds"].max() == cut and ho["ds"].min() > cut and len(ho["ds"].unique()) == 4


def test_end_to_end(tmp_path):
    p, segs = _panel(), _segs()
    cfg = _cfg(p)
    lb = run_round.run(cfg, p, segs, out_root=tmp_path, tables_dir=tmp_path)
    cv = pd.read_parquet(next(tmp_path.glob("*_t_round")) / "cv.parquet")
    _, _, cut = run_round.split_holdout(p, p["ds"].max(), 4)
    assert cv["ds"].max() <= cut                       # holdout không lọt vào cv
    assert {"Naive", "WindowAverage_4", "auto_ets", "croston_opt", "lgbm_global"} <= set(lb["model"])
    # auto_ets chỉ chạy trên segment smooth
    assert set(cv.loc[cv["model"] == "auto_ets", "unique_id"]) <= {"s0", "s1", "s2"}
    sel, cv_sel = select.select_all(cv, segs, p[p["ds"] <= cv["cutoff"].min()], ["Zero"])
    assert set(sel["segment"]) == {"smooth", "intermittent"}
    out = holdout.run(cfg, sel, p, segs, tables_dir=tmp_path)
    assert set(out["method"]) == {"selected", "WindowAverage_4"}
    assert (tmp_path / "holdout_result.csv").exists()
