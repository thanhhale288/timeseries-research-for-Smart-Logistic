"""G7/G8: pipeline dự báo hằng tuần.

Chạy: python -m src.pipeline.run_weekly --config experiments/configs/pipeline_weekly.yaml [--run-date YYYY-MM-DD]

Luồng: kiểm tra đầu vào -> dựng panel (src.data.build_panel.build, tự kiểm schema, dừng sớm nếu sai) -> phân nhóm
-> dự báo từng segment theo model_selection.csv (fit toàn bộ lịch sử) -> bottom-up item->group->TOTAL
-> conformal quantile -> FactForecast -> đối chiếu KHGH tương lai + tồn an toàn -> manifest.json.

Rò rỉ: y = KHGH các tuần <= HISTORY_END (ảnh chụp mới nhất), KHGH sau mốc đó chỉ dùng để ĐỐI CHIẾU, không làm feature.
TODO(open): ghi vào BravoDW (fact_forecast.write_to_bravo), lead time, mức phục vụ chốt, KHGH theo phiên bản.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import importlib.metadata as md
import json
import subprocess
import sys
import time
import warnings
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd
import yaml

from src import config
from src.data import build_panel
from src.features.segmentation import segment_series
from src.models import hierarchy
from src.pipeline import fact_forecast as ff
from src.probabilistic import conformal as cf
from src.probabilistic import safety_stock as ss

DEFAULT_CONFIG = config.CONFIGS_DIR / "pipeline_weekly.yaml"
LIBS = ["pandas", "numpy", "statsforecast", "mlforecast", "lightgbm", "hierarchicalforecast", "pyarrow", "PyYAML"]
BASELINE_SPEC = {"naive": "naive", "seasonal_naive": "seasonal_naive", "window_avg_4": "wa4",
                 "window_avg_13": "wa13", "zero": "zero"}
EXTRA_ALIAS = {"windowaverage4": "window_avg_4", "windowaverage13": "window_avg_13", "seasonalnaive": "seasonal_naive",
               "wa4": "window_avg_4", "wa13": "window_avg_13"}


class PipelineError(RuntimeError):
    pass


# ---------------------------------------------------------------- cấu hình / tiện ích
def _path(p: str | Path | None) -> Path | None:
    if p is None:
        return None
    p = Path(p)
    return p if p.is_absolute() else config.REPO_ROOT / p


def load_config(path: str | Path | dict) -> dict:
    if isinstance(path, dict):
        return path
    with open(_path(path), encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def git_commit() -> str | None:
    try:
        r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=config.REPO_ROOT, capture_output=True,
                           text=True, timeout=10)
        return r.stdout.strip() or None if r.returncode == 0 else None
    except Exception:
        return None


def _sha(path: Path | None) -> str | None:
    if path is None or not path.exists():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def _norm(n: str) -> str:
    return n.lower().replace("_", "").replace("-", "")


def canonical_name(name: str) -> str:
    """Tên trong model_selection/cv (có thể là tên lớp) -> tên registry."""
    from src.models import registry
    known = list(registry._tracks()) + registry.BASELINE_NAMES
    m = {_norm(k): k for k in known}
    m.update(EXTRA_ALIAS)
    return m.get(_norm(name), name)


def get_forecaster(name: str, params: dict | None = None):
    """Registry trước; baseline thiếu trong registry thì lấy từ baselines.make_baseline."""
    from src.models import registry
    canon = canonical_name(name)
    params = (params or {}).get(canon, {})
    try:
        return registry.get_forecaster(canon, **params)
    except KeyError:
        if canon in BASELINE_SPEC:
            from src.models.baselines import make_baseline
            return make_baseline(BASELINE_SPEC[canon])
        raise


# ---------------------------------------------------------------- chọn mô hình
def load_selection(path: Path | None) -> pd.DataFrame | None:
    """model_selection.csv: segment, method, models, weights, ... ; None nếu chưa có."""
    if path is None or not path.exists():
        return None
    return pd.read_csv(path, dtype={"models": str, "weights": str})


def plan_for_segment(sel: pd.DataFrame | None, segment: str, fallback: str) -> tuple[str, list[str], list[float]]:
    """-> (method, models, weights chuẩn hoá). Thiếu => fallback single."""
    if sel is not None:
        row = sel[sel["segment"] == segment]
        if len(row):
            r = row.iloc[0]
            models = [m.strip() for m in str(r["models"]).split(";") if m.strip()]
            method = str(r["method"])
            if models and method in ("single", "mean", "weighted"):
                if method == "weighted":
                    w = [float(x) for x in str(r["weights"]).split(";")]
                    if len(w) != len(models) or sum(w) <= 0:
                        raise PipelineError(f"weights không khớp models ở segment {segment}")
                else:
                    w = [1.0] * len(models)
                    if method == "single":
                        models, w = models[:1], [1.0]
                return method, models, [x / sum(w) for x in w]
    return "single", [fallback], [1.0]


def _point(df: pd.DataFrame) -> pd.DataFrame:
    """Chuẩn hoá đầu ra Forecaster về [unique_id, ds, yhat] (một mô hình)."""
    if "model" in df.columns:
        df = df[df["model"] == df["model"].iloc[0]]
    d = df[["unique_id", "ds", "yhat"]].copy()
    d["unique_id"] = d["unique_id"].astype(str)
    return d


def _maybe_tet(fc, model: str, segment: str | None, tet: dict | None):
    """Bọc TetAdjusted nếu cấu hình bật cho segment và mô hình không phải LightGBM (đã có feature Tết)."""
    from src.models import tet_adjust
    if tet and tet.get("enabled") and segment in set(tet.get("segments", [])) and tet_adjust.should_wrap(canonical_name(model)):
        return tet_adjust.TetAdjusted(fc, offsets=tuple(tet.get("offsets", tet_adjust.DEFAULT_OFFSETS)))
    return fc


def forecast_segment(train: pd.DataFrame, models: list[str], weights: list[float], h: int, params: dict,
                     fallback: str, notes: list[str], segment: str | None = None, tet: dict | None = None) -> pd.DataFrame:
    """Fit toàn bộ lịch sử và dự báo h tuần; gộp theo trọng số. Mô hình lỗi => bỏ + ghi chú; hết => fallback.

    tet: cấu hình điều chỉnh Tết (enabled, segments, offsets); hệ số ước lượng từ chính `train` của segment."""
    parts, ws = [], []
    for m, w in zip(models, weights):
        try:
            fc_m = _maybe_tet(get_forecaster(m, params), m, segment, tet)
            parts.append(_point(fc_m.forecast(train, h)).set_index(["unique_id", "ds"])["yhat"])
            ws.append(w)
        except Exception as e:  # noqa: BLE001 - mô hình lạ không được làm sập cả pipeline
            notes.append(f"mô hình {m} lỗi ({type(e).__name__}: {e}); bỏ qua")
    if not parts:
        notes.append(f"fallback {fallback}")
        parts = [_point(get_forecaster(fallback, params).forecast(train, h)).set_index(["unique_id", "ds"])["yhat"]]
        ws = [1.0]
    comb = sum(p.reindex(parts[0].index).fillna(0.0) * w for p, w in zip(parts, ws)) / sum(ws)
    return comb.clip(lower=0).rename("yhat").reset_index()


# ---------------------------------------------------------------- kiểm tra panel
def validate_panel(p: pd.DataFrame) -> None:
    if list(p.columns[:3]) != ["unique_id", "ds", "y"]:
        raise PipelineError(f"panel_item sai cột: {list(p.columns)}")
    if p["y"].isna().any() or (p["y"] < 0).any():
        raise PipelineError("panel_item có y NaN hoặc âm")
    if (pd.to_datetime(p["ds"]).dt.weekday != 0).any():
        raise PipelineError("panel_item có ds không phải thứ 2")
    if pd.to_datetime(p["ds"]).max() > config.HISTORY_END:
        raise PipelineError("panel_item chứa tuần sau HISTORY_END (rò rỉ KHGH tương lai)")


def check_raw_inputs(cfg: dict) -> None:
    raw = _path(cfg.get("raw_data_dir")) or config.RAW_DATA_DIR
    miss = [n for n in ("DeliveryPlan.csv", "DimItem.csv") if not (raw / n).exists()]
    if miss:
        raise PipelineError(f"thiếu file đầu vào {miss} trong {raw}")


# ---------------------------------------------------------------- hiệu chỉnh
def _load_cv(cfg: dict, segments: pd.DataFrame, notes: list[str]) -> tuple[pd.DataFrame, str]:
    p = _path(cfg.get("cv_selected_path"))
    if p is not None and p.exists():
        cv = pd.read_parquet(p)
        src = str(p)
    else:
        fb = _path(cfg.get("fallback_cv_path"))
        if fb is None or not fb.exists():
            raise PipelineError("không có cv_selected_path lẫn fallback_cv_path để hiệu chỉnh conformal")
        cv = pd.read_parquet(fb)
        if "model" in cv.columns:
            cv = cv[cv["model"].map(canonical_name) == canonical_name(cfg.get("fallback_model", "window_avg_4"))]
        src = f"fallback:{fb}"
        notes.append("cv_selected chưa có: hiệu chỉnh bằng cv baseline fallback")
    cv = cv.copy()
    cv["unique_id"] = cv["unique_id"].astype(str)
    if "segment" not in cv.columns:
        cv = cv.merge(segments[["unique_id", "segment"]], on="unique_id", how="left")
    return cv.dropna(subset=["segment"]), src


def calibrate(point_fc: pd.DataFrame, agg_fc: pd.DataFrame, cv: pd.DataFrame, panel: pd.DataFrame,
              hier: pd.DataFrame, min_n: int, cutoff: pd.Timestamp) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Quantile cho cấp item và cấp group/TOTAL (hiệu chỉnh riêng trên cv đã cộng dồn)."""
    cvs = cf.add_scale(cv, panel)
    tab_item = cf.fit_conformal(cvs, min_n=min_n)
    keys = point_fc[["unique_id"]].assign(cutoff=cutoff)
    item = point_fc.copy()
    item["scale"] = cf.trailing_scale(panel, keys)
    item = cf.apply_conformal(item, tab_item)

    # cấp trên: cộng y, yhat của cv theo (group|TOTAL, ds, cutoff, horizon)
    cv_up = cv.merge(hier.assign(unique_id=hier["unique_id"].astype(str)), on="unique_id", how="inner")
    parts = []
    for lvl, key in (("group", "G:" + cv_up["group_id"].astype(str)), ("total", pd.Series(hierarchy.TOTAL, index=cv_up.index))):
        g = cv_up.assign(uid=key).groupby(["uid", "ds", "cutoff", "horizon"], as_index=False)[["y", "yhat"]].sum()
        g["segment"] = lvl
        parts.append(g.rename(columns={"uid": "unique_id"}))
    cv_agg = pd.concat(parts, ignore_index=True)
    panel_up = hierarchy.aggregate_items(panel, hier, ["y"])
    cv_agg = cf.add_scale(cv_agg, panel_up)
    tab_up = cf.fit_conformal(cv_agg, min_n=min(min_n, 20))
    up = agg_fc.copy()
    up["segment"] = np.where(up["unique_id"] == hierarchy.TOTAL, "total", "group")
    up["scale"] = cf.trailing_scale(panel_up, up[["unique_id"]].assign(cutoff=cutoff))
    up = cf.apply_conformal(up, tab_up)
    info = {"cells_item": tab_item[["segment", "bucket", "n", "source"]].to_dict("records")}
    return item, up, info


def additive_p50(up: pd.DataFrame, item: pd.DataFrame, hier: pd.DataFrame) -> pd.DataFrame:
    """Bảng group/TOTAL: p50 = TỔNG p50 cấp mã (cộng dồn khớp với dashboard cộng item).

    Giữ p50 hiệu chỉnh riêng của cấp đó ở cột p50_own; các quantile khác (p10/p25/p75/p90) là hiệu chỉnh riêng của cấp
    tổng và KHÔNG cộng dồn. Ép p10<=p25<=p50<=p75<=p90 (chỉ động tới cột bị vi phạm sau khi thay p50).
    """
    h = hier.assign(unique_id=hier["unique_id"].astype(str))[["unique_id", "group_id"]]
    it = item.merge(h, on="unique_id", how="left")
    grp = it.assign(uid="G:" + it["group_id"].astype(str)).groupby(["uid", "ds"])["p50"].sum()
    tot = item.groupby("ds")["p50"].sum()
    out = up.copy()
    out["p50_own"] = out["p50"]
    s = np.where(out["unique_id"] == hierarchy.TOTAL,
                 out["ds"].map(tot), pd.Series(list(zip(out["unique_id"], out["ds"])), index=out.index).map(grp))
    out["p50"] = np.asarray(s, dtype=float)
    out["p25"] = np.minimum(out["p25"], out["p50"])
    out["p10"] = np.minimum(out["p10"], out["p25"])
    out["p75"] = np.maximum(out["p75"], out["p50"])
    out["p90"] = np.maximum(out["p90"], out["p75"])
    return out


# ---------------------------------------------------------------- đối chiếu KHGH
def compare_with_plan(item_fc: pd.DataFrame, plan: pd.DataFrame, segments: pd.DataFrame) -> pd.DataFrame:
    """Theo mã: tổng 30/60/90N (tuần 1-4 / 1-9 / 1-13) của P50 và yhat so với KHGH tương lai.

    DemandQty_NN đề xuất = max(KHGH, P50) (plan G7).
    """
    plan = plan.assign(unique_id=plan["unique_id"].astype(str))
    first = item_fc["ds"].min()
    plan = plan.assign(horizon=((pd.to_datetime(plan["ds"]) - first).dt.days // 7 + 1))
    out = segments[["unique_id", "segment", "abc_class"]].copy()
    out["unique_id"] = out["unique_id"].astype(str)
    out = out[out["unique_id"].isin(item_fc["unique_id"].unique())]
    for label, (_, hi) in zip(("30n", "60n", "90n"), (config.HORIZON_BUCKETS["1-4"], (1, 9), (1, config.H))):
        sub = item_fc[item_fc["horizon"] <= hi].groupby("unique_id")[["p50", "yhat"]].sum()
        out[f"p50_{label}"] = out["unique_id"].map(sub["p50"])
        out[f"yhat_{label}"] = out["unique_id"].map(sub["yhat"])
        k = plan[(plan["horizon"] >= 1) & (plan["horizon"] <= hi)].groupby("unique_id")["plan_qty"].sum()
        out[f"khgh_{label}"] = out["unique_id"].map(k).fillna(0.0)
        out[f"demand_qty_{label}"] = np.maximum(out[f"khgh_{label}"], out[f"p50_{label}"])
    return out.reset_index(drop=True)


# ---------------------------------------------------------------- pipeline chính
def run(cfg_in: str | Path | dict = DEFAULT_CONFIG, run_date: str | pd.Timestamp | None = None,
        builder: Callable[[], dict[str, pd.DataFrame]] | None = None) -> Path:
    """Chạy pipeline, trả thư mục kết quả. builder: thay build_panel.build (dùng trong test)."""
    t0 = time.time()
    cfg = load_config(cfg_in)
    rd = pd.Timestamp(run_date or cfg.get("run_date") or pd.Timestamp.today()).normalize()
    h = int(cfg.get("h", config.H))
    if h != config.H:
        raise PipelineError(f"h phải = config.H ({config.H}) vì FactForecast có horizon_week 1..{config.H}")
    out_dir = _path(cfg.get("output_root", config.RUNS_DIR)) / f"{rd:%Y%m%d}_weekly"
    notes: list[str] = []
    fallback = cfg.get("fallback_model", "window_avg_4")

    # 1) đầu vào + panel (build_panel.build tự kiểm schema DeliveryPlan, raise SchemaError nếu sai)
    if builder is None:
        check_raw_inputs(cfg)
        if cfg.get("raw_data_dir"):
            config.RAW_DATA_DIR = _path(cfg["raw_data_dir"])
        builder = lambda: build_panel.build(write=False)  # noqa: E731
    panels = builder()
    panel = panels["panel_item"].assign(unique_id=lambda d: d["unique_id"].astype(str))
    validate_panel(panel)
    hier = panels["hierarchy_item"]
    plan = panels["future_plan_item"]
    price = panels["static_item"].set_index(panels["static_item"]["unique_id"].astype(str))["avg_unit_price"]
    print(f"[panel] {panel['unique_id'].nunique()} chuỗi, ds tới {panel['ds'].max():%Y-%m-%d}")

    # 2) phân nhóm
    segments = segment_series(panel, price)
    seg_of = segments.set_index("unique_id")["segment"]

    # 3) dự báo theo segment
    sel_path = _path(cfg.get("model_selection_path"))
    sel = load_selection(sel_path)
    if sel is None:
        notes.append("model_selection.csv chưa có: dùng fallback cho mọi segment")
    params = cfg.get("model_params") or {}
    fcs, used = [], {}
    for seg, ids in segments.groupby("segment")["unique_id"]:
        method, models, w = plan_for_segment(sel, seg, fallback)
        used[seg] = {"method": method, "models": models, "weights": w, "n_series": int(len(ids))}
        print(f"[forecast] {seg}: {method} {models} ({len(ids)} chuỗi)")
        fcs.append(forecast_segment(panel[panel["unique_id"].isin(set(ids))], models, w, h, params, fallback, notes,
                                    segment=seg, tet=cfg.get("tet_adjust")))
    point = pd.concat(fcs, ignore_index=True).sort_values(["unique_id", "ds"])
    point["horizon"] = point.groupby("unique_id").cumcount() + 1
    if (point.groupby("unique_id").size() != h).any() or point["unique_id"].nunique() != len(segments):
        raise PipelineError("dự báo không đủ h tuần cho mọi chuỗi")
    point["segment"] = point["unique_id"].map(seg_of)

    # 4) bottom-up item -> group -> TOTAL (P50/yhat), rồi conformal quantile
    rec = hierarchy.reconcile(point[["unique_id", "ds", "yhat"]], hier, "bottom_up")
    agg = rec[rec["unique_id"].astype(str).str.startswith("G:") | (rec["unique_id"] == hierarchy.TOTAL)].copy()
    agg["horizon"] = agg.groupby("unique_id")["ds"].rank(method="first").astype(int)
    cv, cv_src = _load_cv(cfg, segments, notes)
    cutoff = pd.to_datetime(panel["ds"]).max()
    item_q, up_q, cal = calibrate(point, agg, cv, panel, hier, int(cfg.get("conformal_min_n", cf.MIN_N)), cutoff)
    up_q = additive_p50(up_q, item_q, hier)
    if up_q["p50"].isna().any():
        raise PipelineError("p50 cộng dồn bị NaN: có group/ds không khớp hierarchy")

    # 5) FactForecast
    names = {u: ("+".join(used[s]["models"]) if used[s]["method"] != "single" else used[s]["models"][0]) + (
        "" if used[s]["method"] == "single" else f"({used[s]['method']})") for u, s in seg_of.items()}
    version = f"{git_commit() or 'nogit'}-sel{_sha(sel_path) or 'fallback'}"
    fact = ff.build(item_q, rd, names, version)
    pq, cs = ff.write(fact, out_dir)
    item_q[["unique_id", "ds", "horizon", "segment", "yhat"]].to_parquet(out_dir / "forecast_point.parquet", index=False)
    up_q[["unique_id", "ds", "horizon", "yhat"] + ff.QCOLS + ["p50_own"]].to_parquet(out_dir / "forecast_aggregate.parquet", index=False)

    # 6) đối chiếu KHGH + tồn an toàn
    cmp_ = compare_with_plan(item_q, plan, segments)
    cmp_.to_csv(out_dir / "comparison_vs_khgh.csv", index=False)
    safety = None
    if cfg.get("safety_stock"):
        with warnings.catch_warnings(record=True) as w_:
            warnings.simplefilter("always")
            safety = ss.recommend(item_q, item_q, segments.set_index("unique_id")["abc_class"], cfg, cv=cv, panel=panel)
        notes += [str(x.message) for x in w_]
        safety.to_csv(out_dir / "safety_stock.csv", index=False)

    # 7) manifest (tái lập, G8)
    tot = {k: float(cmp_[k].sum()) for k in cmp_.columns if k.startswith(("p50_", "khgh_", "demand_qty_"))}
    manifest = {
        "run_date": f"{rd:%Y-%m-%d}", "git_commit": git_commit(), "model_version": version,
        "config": cfg, "n_series": int(len(segments)), "n_fact_rows": int(len(fact)),
        "history_end": f"{config.HISTORY_END:%Y-%m-%d}", "forecast_weeks": [f"{point['ds'].min():%Y-%m-%d}", f"{point['ds'].max():%Y-%m-%d}"],
        "segments": used, "tet_adjust": cfg.get("tet_adjust"), "calibration_source": cv_src, "calibration_cells": cal["cells_item"],
        "model_selection_sha": _sha(sel_path), "libs": {n: _ver(n) for n in LIBS}, "python": sys.version.split()[0],
        "notes": notes, "totals_vs_khgh": tot, "seconds": round(time.time() - t0, 1),
        "open_items": ["TODO(open) write_to_bravo", "TODO(open) lead_time_weeks placeholder",
                       "TODO(open) KHGH theo phiên bản: y = KHGH snapshot, chưa phải thực xuất"],
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(f"[done] {out_dir} ({len(fact)} dòng FactForecast, {manifest['seconds']}s)")
    return out_dir


def _ver(name: str) -> str | None:
    try:
        return md.version(name)
    except md.PackageNotFoundError:
        return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(DEFAULT_CONFIG))
    ap.add_argument("--run-date", default=None)
    a = ap.parse_args()
    run(a.config, a.run_date)


if __name__ == "__main__":
    main()
