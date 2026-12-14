"""Ensemble đơn giản: trung bình top-k và trung bình trọng số nghịch đảo WAPE.

Chỉ giữ ensemble nếu THẮNG mô hình đơn tốt nhất của segment (xem keep_if_better).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.evaluation import metrics

KEYS = ["unique_id", "ds", "cutoff", "horizon", "y"]


def wide(cv: pd.DataFrame, models: list[str]) -> pd.DataFrame:
    """Pivot cv -> một dòng mỗi (unique_id, ds, cutoff), cột = mô hình. Chỉ giữ dòng đủ mọi mô hình."""
    sub = cv[cv["model"].isin(models)]
    w = sub.pivot_table(index=KEYS, columns="model", values="yhat", aggfunc="first")
    return w[models].dropna().reset_index()


def combine(w: pd.DataFrame, models: list[str], weights: list[float]) -> np.ndarray:
    return np.clip(w[models].to_numpy() @ np.asarray(weights, dtype=float), 0, None)


def inverse_wape_weights(wapes: list[float]) -> list[float]:
    inv = 1.0 / np.maximum(np.asarray(wapes, dtype=float), 1e-9)
    return list((inv / inv.sum()).round(6))


def candidates(cv: pd.DataFrame, ranked: list[str], wape_by_model: dict[str, float],
               ks: tuple[int, ...] = (2, 3)) -> list[dict]:
    """Sinh ensemble từ top-k (theo thứ tự ranked). Mỗi phần tử: method, models, weights, wape, rmse, wide."""
    out = []
    for k in ks:
        if len(ranked) < k:
            continue
        models = ranked[:k]
        w = wide(cv, models)
        if w.empty:
            continue
        schemes = {"mean": [1.0 / k] * k, "weighted": inverse_wape_weights([wape_by_model[m] for m in models])}
        for method, wts in schemes.items():
            yhat = combine(w, models, wts)
            out.append({"method": method, "models": models, "weights": wts,
                        "wape": metrics.wape(w["y"], yhat), "rmse": metrics.rmse(w["y"], yhat),
                        "wide": w, "yhat": yhat})
    return out


def keep_if_better(best_single: dict, cands: list[dict], need_rmse: bool) -> dict | None:
    """Ensemble tốt nhất (WAPE thấp nhất) nếu WAPE < mô hình đơn tốt nhất; segment gián đoạn
    (need_rmse) cần thêm RMSE không tệ hơn. Ngược lại None."""
    ok = [c for c in cands if c["wape"] < best_single["wape"] - 1e-12
          and (not need_rmse or c["rmse"] <= best_single["rmse"] + 1e-12)]
    return min(ok, key=lambda c: c["wape"]) if ok else None
