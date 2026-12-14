"""Bảng xếp hạng model x segment x horizon_bucket."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src import config
from src.evaluation import metrics


def _scales(train_panel: pd.DataFrame | None) -> pd.Series:
    """MAE naive theo từng chuỗi (mùa vụ 52 nếu đủ lịch sử, ngược lại 1). 0 -> NaN."""
    if train_panel is None:
        return pd.Series(dtype=float)
    out = {}
    for uid, g in train_panel.sort_values("ds").groupby("unique_id"):
        y = g["y"].to_numpy(dtype=float)
        s = config.SEASON_LENGTH if len(y) > config.SEASON_LENGTH else 1
        if len(y) <= s:
            continue
        sc = np.abs(y[s:] - y[:-s]).mean()
        if sc > 0:
            out[uid] = sc
    return pd.Series(out, dtype=float)


def _mase_agg(g: pd.DataFrame, scales: pd.Series) -> float:
    if scales.empty:
        return float("nan")
    ae = (g["y"] - g["yhat"]).abs().groupby(g["unique_id"]).mean()
    r = (ae / scales.reindex(ae.index)).dropna()
    return float(r.mean()) if len(r) else float("nan")


def _row(g: pd.DataFrame, scales: pd.Series) -> dict:
    return {
        "wape": metrics.wape(g["y"], g["yhat"]),
        "bias_pct": metrics.bias_pct(g["y"], g["yhat"]),
        "mase": _mase_agg(g, scales),
        "rmse": metrics.rmse(g["y"], g["yhat"]),
        "n_series": g["unique_id"].nunique(),
    }


def leaderboard(cv_df: pd.DataFrame, segments_df: pd.DataFrame | None = None,
                train_panel: pd.DataFrame | None = None) -> pd.DataFrame:
    """Cột: model, segment, horizon_bucket, wape, bias_pct, mase, rmse, n_series, rank_wape.

    segment: 'all' + từng segment (nếu có) + 'core' (is_core=True).
    """
    scales = _scales(train_panel)
    seg_groups: dict[str, pd.DataFrame] = {"all": cv_df}
    if segments_df is not None:
        df = cv_df.merge(segments_df[["unique_id", "segment", "is_core"]], on="unique_id", how="inner")
        for s in sorted(df["segment"].dropna().unique()):
            seg_groups[str(s)] = df[df["segment"] == s]
        seg_groups["core"] = df[df["is_core"].astype(bool)]
    buckets = {"all": (1, 10**6), **config.HORIZON_BUCKETS}
    rows = []
    for seg, sdf in seg_groups.items():
        for b, (lo, hi) in buckets.items():
            bdf = sdf[(sdf["horizon"] >= lo) & (sdf["horizon"] <= hi)]
            for model, g in bdf.groupby("model"):
                rows.append({"model": model, "segment": seg, "horizon_bucket": b, **_row(g, scales)})
    lb = pd.DataFrame(rows)
    if lb.empty:
        return lb.assign(rank_wape=[])
    lb["rank_wape"] = lb.groupby(["segment", "horizon_bucket"])["wape"].rank(method="min")
    return lb.sort_values(["segment", "horizon_bucket", "rank_wape"]).reset_index(drop=True)


def save(lb: pd.DataFrame, name: str, out_dir: Path | None = None) -> Path:
    """Ghi reports/tables/<name>.csv."""
    out_dir = Path(out_dir or config.TABLES_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)
    p = out_dir / f"{name}.csv"
    lb.to_csv(p, index=False)
    return p
