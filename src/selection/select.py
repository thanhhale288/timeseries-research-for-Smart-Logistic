"""Chọn mô hình THEO SEGMENT (không theo từng chuỗi) từ cv round 1.

Quy tắc:
- smooth / erratic / short: mô hình có WAPE thấp nhất (mọi horizon gộp).
- intermittent / lumpy: WAPE ưu ái dự báo 0, nên xếp hạng theo trung bình thứ hạng của WAPE, RMSE, MASE
  (bỏ NaN), hoà thì WAPE thấp hơn thắng.
- Chỉ xét mô hình phủ đủ chuỗi của segment (so cùng tập chuỗi).
- Không chọn các mô hình trong not_selectable (Zero, KhghAsForecast, ablation Track D).
- Sau đó thử ensemble top-2/top-3 (mean, weighted); chỉ giữ nếu thắng mô hình đơn (xem ensemble.keep_if_better).

Chạy: python -m src.selection.select --config experiments/configs/round1_item.yaml
Ghi: reports/tables/model_selection.csv (schema cố định) và experiments/runs/round1_latest/cv_selected.parquet
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import pandas as pd
import yaml

from src import config
from src.evaluation import leaderboard
from src.selection import ensemble

INTERMITTENT_SEGMENTS = {"intermittent", "lumpy"}
SELECTION_COLUMNS = ["segment", "method", "models", "weights", "cv_wape", "best_single_model", "best_single_wape"]
FALLBACK_MODEL = {"short": "WindowAverage_13"}   # 'short' chưa có cv (chuỗi mới); mặc định theo plan
SELECTED_COLUMNS = ["unique_id", "ds", "cutoff", "horizon", "segment", "y", "yhat"]


def rank_models(lb: pd.DataFrame, segment: str, not_selectable=()) -> pd.DataFrame:
    """Xếp hạng mô hình của một segment từ leaderboard (horizon_bucket='all'). Cột 'score' nhỏ = tốt."""
    d = lb[(lb["segment"] == segment) & (lb["horizon_bucket"] == "all")
           & ~lb["model"].isin(list(not_selectable))].copy()
    if d.empty:
        return d
    # chỉ so các mô hình phủ ĐỦ chuỗi của segment (vd. CES chỉ chạy trên core thì không được so với mô hình chạy mọi chuỗi)
    d = d[d["n_series"] == d["n_series"].max()].copy()
    if segment in INTERMITTENT_SEGMENTS:
        ranks = d[["wape", "rmse", "mase"]].rank(method="min")
        d["score"] = ranks.mean(axis=1, skipna=True)
    else:
        d["score"] = d["wape"]
    return d.sort_values(["score", "wape"]).reset_index(drop=True)


BASELINE_MODELS = {"Naive", "SeasonalNaive", "WindowAverage_4", "WindowAverage_13"}


def prefer_simple(ranked: pd.DataFrame, min_gain: float) -> pd.Series:
    """Mô hình đơn được chọn: hạng 1; nhưng nếu nó không thắng baseline tốt nhất (theo WAPE) ít nhất min_gain tương đối
    thì dùng baseline (đơn giản nhất ngang hàng). min_gain = 0 => giữ hạng 1."""
    best = ranked.iloc[0]
    base = ranked[ranked["model"].isin(BASELINE_MODELS)]
    if min_gain > 0 and len(base) and best["model"] not in BASELINE_MODELS:
        b = base.sort_values("wape").iloc[0]
        if best["wape"] > b["wape"] * (1.0 - min_gain):
            return b
    return best


def select_all(cv: pd.DataFrame, segs: pd.DataFrame, train_panel: pd.DataFrame | None = None,
               not_selectable=(), min_gain: dict | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Trả (model_selection, cv_selected).

    min_gain: {segment: g} (YAML selection.min_gain). Ở segment có g > 0: (1) mô hình đơn chỉ được chọn khác baseline
    nếu thắng baseline tốt nhất >= g (tương đối, WAPE); (2) ensemble chỉ được giữ nếu thắng mô hình đơn đã chọn >= g
    (plan G5: ghép chỉ giữ khi thắng đơn tốt nhất). Mặc định 0 = hành vi cũ.
    """
    min_gain = min_gain or {}
    lb = leaderboard.leaderboard(cv, segs, train_panel)
    seg_of = segs.set_index("unique_id")["segment"]
    rows, sel_parts = [], []
    for seg in config.SEGMENTS:
        ranked = rank_models(lb, seg, not_selectable)
        if ranked.empty:
            if seg in FALLBACK_MODEL and (seg_of == seg).any():  # TODO(open): chưa có cv cho segment này; dùng baseline theo plan, cv_wape=NaN
                rows.append({"segment": seg, "method": "single", "models": FALLBACK_MODEL[seg], "weights": "1.0",
                             "cv_wape": float("nan"), "best_single_model": FALLBACK_MODEL[seg],
                             "best_single_wape": float("nan")})
            continue
        cv_seg = cv[cv["unique_id"].isin(set(seg_of.index[seg_of == seg]))]
        g = float(min_gain.get(seg, 0.0))
        best = prefer_simple(ranked, g)
        wape_by = dict(zip(ranked["model"], ranked["wape"]))
        # ngưỡng thắng tương đối g: ensemble phải có WAPE < (1-g) * WAPE đơn; RMSE không tệ hơn đơn
        single = {"wape": float(best["wape"]) * (1.0 - g), "rmse": float(best["rmse"])}
        cands = ensemble.candidates(cv_seg, list(ranked["model"]), wape_by)
        # ensemble phải thắng mô hình đơn tốt nhất (mọi mô hình trong segment phủ cùng tập chuỗi)
        win = ensemble.keep_if_better(single, cands, need_rmse=seg in INTERMITTENT_SEGMENTS)
        if win is None:
            m = cv_seg[cv_seg["model"] == best["model"]]
            part = m[["unique_id", "ds", "cutoff", "horizon", "y", "yhat"]]
            row = {"segment": seg, "method": "single", "models": best["model"], "weights": "1.0",
                   "cv_wape": float(best["wape"])}
            if g > 0 and best["model"] != ranked.iloc[0]["model"]:
                row["note"] = f"baseline thay {ranked.iloc[0]['model']} (thắng < {g:.0%})"
        else:
            part = win["wide"][["unique_id", "ds", "cutoff", "horizon", "y"]].assign(yhat=win["yhat"])
            row = {"segment": seg, "method": win["method"], "models": ";".join(win["models"]),
                   "weights": ";".join(f"{x:.4f}" for x in win["weights"]), "cv_wape": float(win["wape"])}
        row.update(best_single_model=best["model"], best_single_wape=float(best["wape"]))
        rows.append(row)
        sel_parts.append(part.assign(segment=seg))
    sel = pd.DataFrame(rows, columns=SELECTION_COLUMNS)
    cv_sel = (pd.concat(sel_parts, ignore_index=True)[SELECTED_COLUMNS] if sel_parts
              else pd.DataFrame(columns=SELECTED_COLUMNS))
    return sel, cv_sel


def latest_run_dir(name: str, root: Path | None = None) -> Path:
    dirs = sorted(Path(root or config.RUNS_DIR).glob(f"*_{name}"))
    if not dirs:
        raise FileNotFoundError(f"chưa có run '{name}'; chạy src.evaluation.run_round trước")
    return dirs[-1]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    a = ap.parse_args()
    cfg = yaml.safe_load(Path(a.config).read_text())
    run_dir = latest_run_dir(cfg["name"])
    cv = pd.read_parquet(run_dir / "cv.parquet")
    segs = pd.read_csv(config.REPO_ROOT / cfg["segments_path"], dtype={"unique_id": str})
    panel = pd.read_parquet(config.REPO_ROOT / cfg["panel_path"])
    panel["unique_id"] = panel["unique_id"].astype(str)
    gains = (cfg.get("selection") or {}).get("min_gain", {})
    sel, cv_sel = select_all(cv, segs, panel[panel["ds"] <= cv["cutoff"].min()], cfg.get("not_selectable", []), gains)
    config.TABLES_DIR.mkdir(parents=True, exist_ok=True)
    sel.to_csv(config.TABLES_DIR / "model_selection.csv", index=False)
    latest = config.RUNS_DIR / "round1_latest"
    if latest.exists():
        shutil.rmtree(latest)
    latest.mkdir(parents=True)
    cv_sel.to_parquet(latest / "cv_selected.parquet", index=False)
    print(f"run: {run_dir.name}")
    print(sel.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
