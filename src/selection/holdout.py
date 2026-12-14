"""Holdout CHẠY MỘT LẦN: fit phương án đã chọn + WindowAverage_4 trên dữ liệu <= HISTORY_END-13 tuần,
dự báo 13 tuần cuối, ghi reports/tables/holdout_result.csv.

Chạy: python -m src.selection.holdout --config experiments/configs/round1_item.yaml
Có sẵn holdout_result.csv thì từ chối chạy lại (tránh chỉnh mô hình theo holdout); --force để ghi đè có chủ đích.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from src import config
from src.evaluation import metrics
from src.evaluation.run_round import _make, load_inputs, split_holdout

_W = pd.Timedelta(weeks=1)
REFERENCE = "WindowAverage_4"


def forecast_selection(sel: pd.DataFrame, train: pd.DataFrame, segs: pd.DataFrame, h: int, cfg: dict) -> pd.DataFrame:
    """Dự báo [unique_id, ds, segment, yhat] của phương án chọn cho từng segment."""
    seg_of = segs.set_index("unique_id")["segment"]
    parts = []
    for r in sel.itertuples():
        ids = set(seg_of.index[seg_of == r.segment])
        sub = train[train["unique_id"].isin(ids)]
        models = r.models.split(";")
        weights = [float(x) for x in r.weights.split(";")]
        acc = None
        for m, wt in zip(models, weights):
            p = _make(m, cfg).forecast(sub, h)[["unique_id", "ds", "yhat"]].rename(columns={"yhat": m})
            acc = p if acc is None else acc.merge(p, on=["unique_id", "ds"], how="inner")
        yhat = np.clip(acc[models].to_numpy() @ np.asarray(weights), 0, None)
        parts.append(acc[["unique_id", "ds"]].assign(yhat=yhat, segment=r.segment))
    return pd.concat(parts, ignore_index=True)


def score(fc: pd.DataFrame, hold: pd.DataFrame, segs: pd.DataFrame, cut: pd.Timestamp, label: str) -> pd.DataFrame:
    """WAPE/Bias theo segment, 'all', 'core' x bucket horizon."""
    m = fc.merge(hold, on=["unique_id", "ds"], how="inner").merge(segs[["unique_id", "segment", "is_core"]],
                                                                 on="unique_id", how="inner", suffixes=("_f", ""))
    m["horizon"] = ((m["ds"] - cut) / _W).astype(int)
    groups = {"all": m, "core": m[m["is_core"].astype(bool)], **{s: g for s, g in m.groupby("segment")}}
    buckets = {"all": (1, 10**6), **config.HORIZON_BUCKETS}
    rows = []
    for seg, g in groups.items():
        for b, (lo, hi) in buckets.items():
            d = g[(g["horizon"] >= lo) & (g["horizon"] <= hi)]
            if len(d):
                rows.append({"method": label, "segment": seg, "horizon_bucket": b,
                             "wape": metrics.wape(d["y"], d["yhat"]), "bias_pct": metrics.bias_pct(d["y"], d["yhat"]),
                             "n_series": d["unique_id"].nunique()})
    return pd.DataFrame(rows)


def run(cfg: dict, sel: pd.DataFrame, panel: pd.DataFrame, segs: pd.DataFrame, tables_dir: Path | None = None) -> pd.DataFrame:
    h = cfg.get("h", config.H)
    hist_end = pd.Timestamp(cfg.get("history_end", config.HISTORY_END))
    train, hold, cut = split_holdout(panel, hist_end, cfg.get("holdout_weeks", 13))
    assert train["ds"].max() <= cut
    fc_sel = forecast_selection(sel, train, segs, h, cfg)
    fc_ref = _make("window_avg_4", cfg).forecast(train, h)[["unique_id", "ds", "yhat"]]
    hold = hold[["unique_id", "ds", "y"]]
    out = pd.concat([score(fc_sel, hold, segs, cut, "selected"), score(fc_ref, hold, segs, cut, REFERENCE)],
                    ignore_index=True)
    out_dir = Path(tables_dir or config.TABLES_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)
    out.to_csv(out_dir / "holdout_result.csv", index=False)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    if (config.TABLES_DIR / "holdout_result.csv").exists() and not a.force:
        raise SystemExit("holdout_result.csv đã có: holdout chỉ chạy MỘT lần (dùng --force nếu chủ đích).")
    cfg = yaml.safe_load(Path(a.config).read_text())
    panel, segs = load_inputs(cfg)
    sel = pd.read_csv(config.TABLES_DIR / "model_selection.csv", dtype=str)
    out = run(cfg, sel, panel, segs)
    print(out[out["horizon_bucket"] == "all"].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
