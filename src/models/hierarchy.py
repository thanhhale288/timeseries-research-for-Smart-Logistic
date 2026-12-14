"""Track F: đối chiếu phân cấp item -> group -> TOTAL (hierarchicalforecast).

reconcile(base_forecasts, hierarchy, method):
- base_forecasts: [unique_id, ds, <cột mô hình...>]. unique_id là item (cấp đáy); có thể có thêm
  hàng của "G:<group_id>" và "TOTAL" (cấp trên); nếu thiếu thì tự tính bằng tổng (chỉ bottom-up cần đáy).
- hierarchy: [unique_id, group_id] (mỗi item thuộc 1 group).
- method: 'bottom_up' | 'mint_shrink'.
  mint_shrink cần residual: truyền insample = [unique_id, ds, y] (thực tế cấp item) và
  fitted = [unique_id, ds, <cột mô hình>] (giá trị fit trong mẫu, cùng tên cột mô hình). Cấp trên
  được cộng từ cấp item. Đã kiểm tra chạy được với fitted giả. TODO(open): fitted in-sample thật
  chưa có từ Forecaster hiện tại (forecast() chỉ trả tương lai); cần residual từ backtest/CV hoặc mở
  rộng giao thức. Thiếu insample/fitted => NotImplementedError. MinT không ép yhat >= 0 (clip sẽ phá
  tính cộng dồn); chỉ bottom-up clip.
Đầu ra: [unique_id, ds, <cột mô hình>] đủ 3 cấp, các tổng khớp nhau.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

TOTAL = "TOTAL"


def build_summing(hierarchy: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, np.ndarray], list[str]]:
    """S_df (hàng: TOTAL, groups, items; cột: items) và tags theo cấp."""
    h = hierarchy.drop_duplicates("unique_id").sort_values("unique_id")
    items = h["unique_id"].astype(str).tolist()
    groups = sorted(h["group_id"].astype(str).unique())
    S_item = np.eye(len(items))
    S_grp = np.stack([(h["group_id"].astype(str) == g).to_numpy(float) for g in groups])
    S = np.vstack([np.ones((1, len(items))), S_grp, S_item])
    ids = [TOTAL] + [f"G:{g}" for g in groups] + items
    S_df = pd.DataFrame(S, columns=items)
    S_df.insert(0, "unique_id", ids)
    tags = {"TOTAL": np.array([TOTAL]), "group": np.array([f"G:{g}" for g in groups]), "item": np.array(items)}
    return S_df, tags, items


def aggregate_items(df: pd.DataFrame, hierarchy: pd.DataFrame, value_cols: list[str]) -> pd.DataFrame:
    """Cộng cấp item lên group và TOTAL; trả đủ 3 cấp [unique_id, ds, value_cols]."""
    m = dict(zip(hierarchy["unique_id"].astype(str), hierarchy["group_id"].astype(str)))
    d = df.copy()
    d["unique_id"] = d["unique_id"].astype(str)
    d = d[d["unique_id"].isin(m)]
    d["g"] = "G:" + d["unique_id"].map(m)
    grp = d.groupby(["g", "ds"], as_index=False)[value_cols].sum().rename(columns={"g": "unique_id"})
    tot = d.groupby("ds", as_index=False)[value_cols].sum()
    tot.insert(0, "unique_id", TOTAL)
    return pd.concat([tot, grp, d[["unique_id", "ds"] + value_cols]], ignore_index=True)


def reconcile(base_forecasts: pd.DataFrame, hierarchy: pd.DataFrame, method: str = "bottom_up",
              insample: pd.DataFrame | None = None, fitted: pd.DataFrame | None = None) -> pd.DataFrame:
    from hierarchicalforecast.core import HierarchicalReconciliation
    from hierarchicalforecast.methods import BottomUp, MinTrace

    if method not in ("bottom_up", "mint_shrink"):
        raise ValueError(f"method không hợp lệ: {method}")
    models = [c for c in base_forecasts.columns if c not in ("unique_id", "ds")]
    S_df, tags, items = build_summing(hierarchy)
    base = base_forecasts.copy()
    base["unique_id"] = base["unique_id"].astype(str)
    bottom = base[base["unique_id"].isin(items)]
    full = aggregate_items(bottom, hierarchy, models)   # mọi cấp, nhất quán với đáy
    # nếu người dùng đưa dự báo cấp trên (cho MinT) thì dùng chúng thay vì tổng
    upper = base[~base["unique_id"].isin(items)]
    if len(upper):
        key = ["unique_id", "ds"]
        full = pd.concat([full.merge(upper[key], on=key, how="left", indicator=True).query("_merge=='left_only'")
                          .drop(columns="_merge"), upper], ignore_index=True)

    Y_df = None
    if method == "mint_shrink":
        if insample is None or fitted is None:
            # TODO(open): cần fitted in-sample/residual CV, xem docstring đầu file
            raise NotImplementedError("mint_shrink cần insample + fitted (TODO(open) trong hierarchy.py)")
        act = aggregate_items(insample.rename(columns={"y": "y"}), hierarchy, ["y"])
        fit = aggregate_items(fitted, hierarchy, models)
        Y_df = act.merge(fit, on=["unique_id", "ds"], how="inner")
        recon = [MinTrace(method="mint_shrink")]
        out_tag = "MinTrace_method-mint_shrink"
    else:
        recon = [BottomUp()]
        out_tag = "BottomUp"

    hrec = HierarchicalReconciliation(reconcilers=recon)
    res = hrec.reconcile(Y_hat_df=full, S_df=S_df, tags=tags, Y_df=Y_df)
    res = pd.DataFrame(res)
    out = res[["unique_id", "ds"]].copy()
    for m in models:
        col = f"{m}/{out_tag}"
        if col not in res.columns:   # tên cột có thể khác theo phiên bản thư viện
            col = [c for c in res.columns if c.startswith(f"{m}/")][0]
        out[m] = np.clip(res[col].to_numpy(float), 0.0, None) if method == "bottom_up" else res[col].to_numpy(float)
    return out
