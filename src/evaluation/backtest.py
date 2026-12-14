"""Backtest cửa sổ mở rộng (expanding window), chống rò rỉ."""
from __future__ import annotations

import time
from typing import Sequence

import numpy as np
import pandas as pd

from src import config

_W = pd.Timedelta(weeks=1)


def make_cutoffs(panel: pd.DataFrame, h: int = config.H, n_windows: int = config.N_WINDOWS,
                 step: int = config.STEP_SIZE) -> list[pd.Timestamp]:
    """Cutoff tăng dần; cutoff cuối thoả cutoff + h tuần <= ds lớn nhất."""
    last = panel["ds"].max() - h * _W
    first = panel["ds"].min()
    cuts = [last - k * step * _W for k in range(n_windows)]
    return sorted(c for c in cuts if c >= first)


def cutoff_info(cutoffs: Sequence[pd.Timestamp], h: int = config.H) -> pd.DataFrame:
    """Mỗi cutoff: cửa sổ dự báo (cutoff, cutoff+h tuần] có chứa tuần Tết không."""
    rows = []
    for c in cutoffs:
        lo, hi = c + _W, c + h * _W
        # tuần chứa Tết = thứ 2 của tuần đó
        tets = [t for t in config.TET_DATES if lo <= t - pd.Timedelta(days=t.weekday()) <= hi]
        rows.append({"cutoff": c, "first_ds": lo, "last_ds": hi,
                     "covers_tet": bool(tets), "tet": tets[0].date().isoformat() if tets else ""})
    return pd.DataFrame(rows)


def _one(fc, train: pd.DataFrame, h: int) -> pd.DataFrame:
    out = fc.forecast(train, h)
    if "model" not in out.columns:
        out = out.assign(model=fc.name)
    return out[["unique_id", "ds", "model", "yhat"]]


def run_backtest(panel: pd.DataFrame, forecasters: list, h: int = config.H,
                 n_windows: int = config.N_WINDOWS, step: int = config.STEP_SIZE,
                 verbose: bool = True) -> pd.DataFrame:
    """Trả cv_df [unique_id, ds, cutoff, horizon, model, y, yhat]. attrs['cutoff_info'] có metadata Tết."""
    panel = panel[["unique_id", "ds", "y"]].sort_values(["unique_id", "ds"]).reset_index(drop=True)
    cutoffs = make_cutoffs(panel, h, n_windows, step)
    info = cutoff_info(cutoffs, h)
    if verbose:
        print(info.to_string(index=False))
    parts = []
    for c in cutoffs:
        train = panel[panel["ds"] <= c]
        assert train["ds"].max() <= c, "rò rỉ: train có ds > cutoff"
        actual = panel[(panel["ds"] > c) & (panel["ds"] <= c + h * _W)]
        # chuỗi bắt đầu sau cutoff không có train -> tự bị bỏ
        for fc in forecasters:
            t0 = time.time()
            pred = _one(fc, train, h)
            m = pred.merge(actual, on=["unique_id", "ds"], how="inner")
            m["cutoff"] = c
            m["horizon"] = ((m["ds"] - c) / _W).astype(int)
            m = m[(m["horizon"] >= 1) & (m["horizon"] <= h)]
            parts.append(m)
            if verbose:
                print(f"cutoff={c.date()} model={fc.name} {time.time() - t0:.2f}s rows={len(m)}")
    cols = ["unique_id", "ds", "cutoff", "horizon", "model", "y", "yhat"]
    cv = pd.concat(parts, ignore_index=True)[cols] if parts else pd.DataFrame(columns=cols)
    cv.attrs["cutoff_info"] = info
    return cv
