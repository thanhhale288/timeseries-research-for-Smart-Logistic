"""Round 1: backtest nhiều Forecaster theo segment trên panel đã cắt holdout.

Chạy: python -m src.evaluation.run_round --config experiments/configs/round1_item.yaml
"""
from __future__ import annotations

import argparse
import datetime as dt
import random
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from src import config
from src.evaluation import backtest, leaderboard
from src.models.registry import get_forecaster

_W = pd.Timedelta(weeks=1)


def split_holdout(panel: pd.DataFrame, history_end: pd.Timestamp, holdout_weeks: int) -> tuple[pd.DataFrame, pd.DataFrame, pd.Timestamp]:
    """Tách panel: (train_cv, holdout, holdout_cut). holdout = ds > history_end - holdout_weeks tuần."""
    cut = pd.Timestamp(history_end) - holdout_weeks * _W
    panel = panel[panel["ds"] <= history_end]
    return panel[panel["ds"] <= cut], panel[panel["ds"] > cut], cut


def load_inputs(cfg: dict) -> tuple[pd.DataFrame, pd.DataFrame | None]:
    panel = pd.read_parquet(config.REPO_ROOT / cfg["panel_path"])
    panel["ds"] = pd.to_datetime(panel["ds"])
    panel["unique_id"] = panel["unique_id"].astype(str)
    segs = None
    seg_path = config.REPO_ROOT / cfg.get("segments_path", "reports/tables/series_segments.csv")
    if seg_path.exists():
        segs = pd.read_csv(seg_path, dtype={"unique_id": str})
        if "is_core" not in segs.columns:
            segs["is_core"] = True
    return panel, segs


def scope_ids(scope, panel: pd.DataFrame, segs: pd.DataFrame | None) -> set[str]:
    """Tập unique_id theo scope của nhóm. scope='all' -> mọi chuỗi trong panel."""
    all_ids = set(panel["unique_id"].unique())
    if scope == "all" or scope is None:
        return all_ids
    if segs is None:
        raise ValueError("scope theo segment cần series_segments.csv")
    m = segs["segment"].isin(scope["segments"])
    if scope.get("include_core", False):
        m |= segs["is_core"].astype(bool)
    return all_ids & set(segs.loc[m, "unique_id"])


def _make(name: str, cfg: dict):
    kw = dict(cfg.get("model_params", {}).get(name, {}))
    if name.startswith("lgbm"):
        kw.setdefault("n_jobs", cfg.get("lgbm_n_jobs", config.N_JOBS))
    elif name not in ("naive", "seasonal_naive", "window_avg_4", "window_avg_13", "zero"):
        kw.setdefault("n_jobs", cfg.get("stats_n_jobs", config.N_JOBS))
    return get_forecaster(name, **kw)


def run(cfg: dict, panel: pd.DataFrame | None = None, segs: pd.DataFrame | None = None,
        out_root: Path | None = None, tables_dir: Path | None = None) -> pd.DataFrame:
    random.seed(config.SEED)
    np.random.seed(config.SEED)
    if panel is None:
        panel, segs = load_inputs(cfg)
    h, nw, step = cfg.get("h", config.H), cfg.get("n_windows", config.N_WINDOWS), cfg.get("step", config.STEP_SIZE)
    hist_end = pd.Timestamp(cfg.get("history_end", config.HISTORY_END))
    train, _hold, cut = split_holdout(panel, hist_end, cfg.get("holdout_weeks", 13))
    print(f"Holdout giữ riêng: ds > {cut.date()} (backtest chỉ dùng ds <= {cut.date()})")

    budget = cfg.get("budget_minutes", 25) * 60
    t_start = time.time()
    parts, timings = [], []
    for grp in cfg["groups"]:
        if not grp.get("enabled", True):
            timings += [{"group": grp["id"], "model": m, "seconds": 0.0, "n_series": 0, "status": "disabled"}
                        for m in grp["models"]]
            continue
        ids = scope_ids(grp.get("scope", "all"), train, segs)
        sub = train[train["unique_id"].isin(ids)]
        for m in grp["models"]:
            if time.time() - t_start > budget:
                timings.append({"group": grp["id"], "model": m, "seconds": 0.0, "n_series": len(ids),
                                "status": "skipped_budget"})
                continue
            t0 = time.time()
            cv = backtest.run_backtest(sub, [_make(m, cfg)], h=h, n_windows=nw, step=step, verbose=False)
            cv.attrs = {}  # attrs chứa DataFrame làm concat lỗi
            parts.append(cv)
            sec = time.time() - t0
            timings.append({"group": grp["id"], "model": m, "seconds": round(sec, 1), "n_series": len(ids),
                            "status": "ok"})
            print(f"[{grp['id']}] {m}: {sec:.1f}s, {len(ids)} chuỗi, {len(cv)} dòng")
    for k, v in cfg.get("skipped", {}).items():
        timings.append({"group": k, "model": "-", "seconds": 0.0, "n_series": 0, "status": v})
    cv = pd.concat(parts, ignore_index=True)
    cuts = sorted(cv["cutoff"].unique())
    info = backtest.cutoff_info([pd.Timestamp(c) for c in cuts], h)
    assert cv["ds"].max() <= cut, "rò rỉ: cv chạm holdout"

    first_cut = cuts[0]
    lb = leaderboard.leaderboard(cv, segs, train[train["ds"] <= first_cut])

    out_root = Path(out_root or config.RUNS_DIR)
    run_dir = out_root / f"{dt.date.today():%Y%m%d}_{cfg['name']}"
    run_dir.mkdir(parents=True, exist_ok=True)
    cv.attrs = {}
    cv.to_parquet(run_dir / "cv.parquet", index=False)
    lb.to_csv(run_dir / "leaderboard.csv", index=False)
    info.to_csv(run_dir / "cutoff_info.csv", index=False)
    pd.DataFrame(timings).to_csv(run_dir / "timings.csv", index=False)
    (run_dir / "config_used.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True))
    leaderboard.save(lb, "leaderboard_round1", tables_dir)
    print(info.to_string(index=False))
    print(f"Tổng {time.time() - t_start:.0f}s. Đã ghi {run_dir}")
    return lb


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    a = ap.parse_args()
    cfg = yaml.safe_load(Path(a.config).read_text())
    run(cfg)


if __name__ == "__main__":
    main()
