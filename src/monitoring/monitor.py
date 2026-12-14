"""G8: giám sát sau mỗi tuần: WAPE/Bias của tuần vừa qua theo segment, cảnh báo.

compare_actuals(fact_prev_runs, panel_new, segments) -> bảng [run_date, segment, n_rows, wape, bias_pct, ...]
check_alerts(metrics, baseline_wape, ...) -> danh sách cảnh báo (WAPE > 1.3 x WAPE backtest, lỗi schema).

Lưu ý: "thực tế" ở đây là panel_new = KHGH snapshot mới, CHƯA phải thực xuất (TODO(open): FactInventoryIssue).
So sánh bằng yhat (dự báo điểm, cùng thước đo với backtest) nếu có cột yhat; không thì dùng p50.
Chạy: python -m src.monitoring.monitor --runs-dir experiments/runs
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src import config
from src.pipeline import fact_forecast as ff

ALERT_RATIO = 1.3          # plan G8: cảnh báo khi WAPE tăng > 30% so với backtest
MIN_ACTUAL_ROWS = 30       # ít hơn thì không đủ tin để cảnh báo


def load_prev_runs(runs_dir: Path = config.RUNS_DIR) -> pd.DataFrame:
    """Gộp FactForecast các lần chạy trước (+ yhat từ forecast_point.parquet nếu có)."""
    frames = []
    for d in sorted(Path(runs_dir).glob("*_weekly")):
        p = d / "fact_forecast.parquet"
        if not p.exists():
            continue
        f = pd.read_parquet(p)
        pt = d / "forecast_point.parquet"
        if pt.exists():
            y = pd.read_parquet(pt)[["unique_id", "ds", "yhat"]].rename(columns={"unique_id": "item_id", "ds": "week_start"})
            y["item_id"] = y["item_id"].astype("int64")
            f = f.merge(y, on=["item_id", "week_start"], how="left")
        frames.append(f)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=ff.COLUMNS)


def compare_actuals(fact_prev_runs: pd.DataFrame, panel_new: pd.DataFrame, segments: pd.DataFrame,
                    last_n_weeks: int | None = 1) -> pd.DataFrame:
    """WAPE và Bias% theo (run_date, segment) trên các tuần đã có thực tế trong panel_new.

    last_n_weeks: chỉ lấy N tuần thực tế gần nhất (mặc định 1 = tuần vừa qua); None = mọi tuần trùng.
    segments: [unique_id, segment].
    """
    f = fact_prev_runs.copy()
    col = "yhat" if "yhat" in f.columns and f["yhat"].notna().any() else "p50"
    p = panel_new.assign(item_id=panel_new["unique_id"].astype("int64"), week_start=pd.to_datetime(panel_new["ds"]))
    if last_n_weeks:
        weeks = sorted(p["week_start"].unique())[-last_n_weeks:]
        p = p[p["week_start"].isin(weeks)]
    m = f.merge(p[["item_id", "week_start", "y"]], on=["item_id", "week_start"], how="inner")
    seg = segments.assign(item_id=segments["unique_id"].astype("int64"))[["item_id", "segment"]]
    m = m.merge(seg, on="item_id", how="left")
    m["segment"] = m["segment"].fillna("unknown")
    m["err"] = m[col] - m["y"]
    rows = []
    for (rd, s), g in list(m.groupby(["run_date", "segment"])) + [((rd, "all"), g) for rd, g in m.groupby("run_date")]:
        tot = g["y"].sum()
        rows.append({"run_date": rd, "segment": s, "n_rows": len(g), "forecast_col": col,
                     "wape": g["err"].abs().sum() / tot if tot > 0 else np.nan,
                     "bias_pct": g["err"].sum() / tot if tot > 0 else np.nan,
                     "weeks": sorted({f"{w:%Y-%m-%d}" for w in g["week_start"]})[-1]})
    return pd.DataFrame(rows, columns=["run_date", "segment", "n_rows", "forecast_col", "wape", "bias_pct", "weeks"])


def baseline_wape(selection_path: Path | None = None, leaderboard_path: Path | None = None) -> dict[str, float]:
    """WAPE backtest theo segment: ưu tiên model_selection.csv (cv_wape), không có thì leaderboard (bucket 'all')."""
    sp = selection_path or config.TABLES_DIR / "model_selection.csv"
    if Path(sp).exists():
        s = pd.read_csv(sp)
        return dict(zip(s["segment"], s["cv_wape"].astype(float)))
    lp = leaderboard_path or config.TABLES_DIR / "leaderboard_baseline.csv"
    if Path(lp).exists():
        lb = pd.read_csv(lp)
        if "horizon_bucket" in lb:
            lb = lb[lb["horizon_bucket"] == "all"]
        best = lb.sort_values("wape").groupby("segment").first()["wape"]
        return best.astype(float).to_dict()
    return {}


def check_alerts(metrics: pd.DataFrame, base: dict[str, float], ratio: float = ALERT_RATIO,
                 min_rows: int = MIN_ACTUAL_ROWS, fact_latest: pd.DataFrame | None = None) -> list[str]:
    """Cảnh báo: WAPE > ratio x WAPE backtest, hoặc FactForecast lỗi schema."""
    alerts: list[str] = []
    if fact_latest is not None:
        alerts += [f"SCHEMA: {e}" for e in ff.validate(fact_latest)]
    for r in metrics.itertuples():
        b = base.get(r.segment)
        if b is None or not np.isfinite(r.wape) or r.n_rows < min_rows:
            continue
        if r.wape > ratio * b:
            alerts.append(f"WAPE segment={r.segment} run={r.run_date}: {r.wape:.3f} > {ratio} x {b:.3f} (backtest)")
    return alerts


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", default=str(config.RUNS_DIR))
    ap.add_argument("--panel", default=str(config.PROCESSED_DIR / "panel_item.parquet"))
    ap.add_argument("--segments", default=str(config.TABLES_DIR / "series_segments.csv"))
    a = ap.parse_args()
    prev = load_prev_runs(Path(a.runs_dir))
    if prev.empty:
        print("chưa có lần chạy nào để giám sát")
        return
    seg = pd.read_csv(a.segments, dtype={"unique_id": str})
    met = compare_actuals(prev, pd.read_parquet(a.panel), seg)
    print(met.round(3).to_string(index=False))
    latest = prev[prev["run_date"] == prev["run_date"].max()][ff.COLUMNS]
    for al in check_alerts(met, baseline_wape(), fact_latest=latest):
        print("ALERT", al)
    if met.empty:
        print("chưa có tuần thực tế nào trùng tuần dự báo (panel mới nhất tới", pd.read_parquet(a.panel)["ds"].max().date(), ")")


if __name__ == "__main__":
    main()
