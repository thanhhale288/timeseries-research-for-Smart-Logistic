"""Chạy backtest baseline: python -m src.evaluation.run_baseline --config experiments/configs/baseline_item.yaml"""
from __future__ import annotations

import argparse
import datetime as dt
import random
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from src import config
from src.evaluation import backtest, leaderboard
from src.models.baselines import make_baseline


def run(cfg: dict, cfg_path: Path | None = None, out_root: Path | None = None) -> pd.DataFrame:
    random.seed(config.SEED)
    np.random.seed(config.SEED)
    panel = pd.read_parquet(config.REPO_ROOT / cfg["panel_path"])
    panel["ds"] = pd.to_datetime(panel["ds"])
    panel["unique_id"] = panel["unique_id"].astype(str)
    panel = panel[panel["ds"] <= config.HISTORY_END]

    seg_path = config.REPO_ROOT / cfg.get("segments_path", "reports/tables/series_segments.csv")
    segs = None
    if seg_path.exists():
        segs = pd.read_csv(seg_path, dtype={"unique_id": str})
        if "is_core" not in segs.columns:
            segs["is_core"] = True
        if cfg.get("core_only", False):
            panel = panel[panel["unique_id"].isin(segs.loc[segs["is_core"].astype(bool), "unique_id"])]
    elif cfg.get("core_only", False):
        print(f"CẢNH BÁO: không thấy {seg_path}, bỏ lọc is_core.")

    h, nw, step = cfg.get("h", config.H), cfg.get("n_windows", config.N_WINDOWS), cfg.get("step", config.STEP_SIZE)
    fcs = [make_baseline(s) for s in cfg["baselines"] if s != "khgh"]
    cv = backtest.run_backtest(panel, fcs, h=h, n_windows=nw, step=step)

    first_cut = cv["cutoff"].min()
    lb = leaderboard.leaderboard(cv, segs, panel[panel["ds"] <= first_cut])

    out_root = out_root or config.RUNS_DIR
    run_dir = Path(out_root) / f"{dt.date.today():%Y%m%d}_{cfg['name']}"
    run_dir.mkdir(parents=True, exist_ok=True)
    info = cv.attrs.pop("cutoff_info")  # DataFrame không serialize được vào parquet attrs
    cv.to_parquet(run_dir / "cv.parquet", index=False)
    lb.to_csv(run_dir / "leaderboard.csv", index=False)
    (run_dir / "config_used.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True))
    info.to_csv(run_dir / "cutoff_info.csv", index=False)
    leaderboard.save(lb, "leaderboard_baseline")
    print(f"Đã ghi {run_dir}")
    return lb


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    a = ap.parse_args()
    cfg = yaml.safe_load(Path(a.config).read_text())
    lb = run(cfg, Path(a.config))
    show = lb[lb["horizon_bucket"] == "all"][["model", "segment", "wape", "bias_pct", "mase", "rank_wape"]]
    print(show.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
