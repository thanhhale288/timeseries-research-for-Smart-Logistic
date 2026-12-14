"""Panel giả dùng chung cho tests/test_models_*.py (không chứa test)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import FREQ


def make_panel(n_series: int = 12, n_weeks: int = 120, end: str = "2026-11-30", seed: int = 0,
               intermittent_frac: float = 0.4) -> pd.DataFrame:
    """Panel giả [unique_id, ds, y]: một phần mượt có mùa vụ, một phần gián đoạn."""
    rng = np.random.default_rng(seed)
    ds = pd.date_range(end=end, periods=n_weeks, freq=FREQ)
    t = np.arange(n_weeks)
    parts = []
    for i in range(n_series):
        base = rng.uniform(50, 500)
        if i < n_series * intermittent_frac:
            y = rng.poisson(0.3, n_weeks) * rng.uniform(1, 5, n_weeks) * base * 0.2
        else:
            y = base * (1 + 0.3 * np.sin(2 * np.pi * t / 52)) * rng.uniform(0.7, 1.3, n_weeks)
        parts.append(pd.DataFrame({"unique_id": f"{600000 + i}", "ds": ds, "y": np.round(y)}))
    return pd.concat(parts, ignore_index=True)


def check_forecast(train: pd.DataFrame, fc: pd.DataFrame, h: int) -> None:
    """Kiểm tra hợp đồng Forecaster: số dòng, ds kế tiếp, yhat >= 0, không NaN."""
    assert list(fc.columns[:3]) == ["unique_id", "ds", "yhat"]
    n = train["unique_id"].nunique()
    assert len(fc) == n * h
    assert not fc["yhat"].isna().any()
    assert (fc["yhat"] >= 0).all()
    last = train.groupby("unique_id")["ds"].max()
    for uid, sub in fc.groupby("unique_id"):
        exp = pd.date_range(last[uid] + pd.Timedelta(days=7), periods=h, freq=FREQ)
        assert list(sub.sort_values("ds")["ds"]) == list(exp)
