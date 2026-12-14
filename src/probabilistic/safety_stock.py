"""G6: định mức đề xuất = nhu cầu dự báo trong lead time + tồn an toàn.

Công thức (mỗi mã):
    P50_LT      = nhu cầu trung vị trong lead time (L tuần)
    Q_SL        = quantile mức phục vụ SL của TỔNG nhu cầu trong L tuần
    tồn an toàn = max(Q_SL - P50_LT, 0)
    định mức    = P50_LT + tồn an toàn   (= Q_SL)

Quantile của tổng nhiều tuần KHÁC tổng quantile từng tuần (cộng P90 từng tuần quá lớn, vì các tuần không
đồng thời cực đoan). Hai cách xấp xỉ:
  1. 'conformal_window' (mặc định): hiệu chỉnh conformal trực tiếp trên TỔNG cửa sổ L tuần của backtest
     (cùng kiểu phần dư tỉ lệ như conformal.py) -> không cần giả định độc lập, bắt được tương quan giữa tuần.
  2. 'independent_normal' (dự phòng khi không có cv): sigma_tuần ~ (p90-p10)/(2*1.2816); tổng L tuần giả định
     độc lập => sigma_tổng = căn(tổng sigma^2); Q = tổng p50 + z*sigma_tổng. Đây là xấp xỉ thô, thường hơi thấp
     nếu nhu cầu tự tương quan, và xấp xỉ chuẩn kém với chuỗi nhiều số 0.

TODO(open): mức phục vụ theo ABC (A 95%, B/C 90%) là ĐỀ XUẤT, chờ nghiệp vụ chốt (plan G6).
TODO(open): lead time CHƯA BIẾT (plan câu hỏi mở 4): bắt buộc khai trong YAML (safety_stock.lead_time_weeks);
giá trị trong pipeline_weekly.yaml chỉ là placeholder.
"""
from __future__ import annotations

import warnings
from statistics import NormalDist

import numpy as np
import pandas as pd

from src import config
from src.probabilistic.conformal import SCALE_FLOOR, MIN_N, add_scale

DEFAULT_SERVICE = {"A": 0.95, "B": 0.90, "C": 0.90}


def check_params(cfg: dict) -> tuple[int, dict[str, float], str]:
    """Đọc cfg['safety_stock']; lead time bắt buộc (không có giá trị mặc định)."""
    ss = cfg.get("safety_stock") or {}
    if ss.get("lead_time_weeks") is None:
        raise ValueError("safety_stock.lead_time_weeks bắt buộc. TODO(open): lead time chưa biết, cần nghiệp vụ/mua hàng cung cấp.")
    lt = int(ss["lead_time_weeks"])
    if not 1 <= lt <= config.H:
        raise ValueError(f"lead_time_weeks phải trong 1..{config.H}, nhận {lt}")
    if ss.get("lead_time_is_placeholder", True):
        warnings.warn("TODO(open): lead_time_weeks là placeholder, chưa được nghiệp vụ xác nhận.", stacklevel=2)
    sl = {**DEFAULT_SERVICE, **(ss.get("service_level") or {})}
    for k, v in sl.items():
        if not 0.5 < float(v) < 1:
            raise ValueError(f"service_level[{k}]={v} phải trong (0.5, 1)")
    return lt, {k: float(v) for k, v in sl.items()}, ss.get("method", "conformal_window")


def reorder_level(p50_lt: float, q_lt: float) -> tuple[float, float]:
    """(tồn an toàn, định mức) từ P50 trong LT và quantile mức phục vụ của tổng LT."""
    safety = max(q_lt - p50_lt, 0.0)
    return safety, p50_lt + safety


def independent_normal_total(weekly: pd.DataFrame, level: float, lead_weeks: int) -> pd.DataFrame:
    """weekly [unique_id, horizon, p10, p50, p90] -> [unique_id, p50_lt, q_lt] theo xấp xỉ độc lập-chuẩn."""
    z90 = NormalDist().inv_cdf(0.90)
    z = NormalDist().inv_cdf(level)
    w = weekly[weekly["horizon"] <= lead_weeks].copy()
    w["var"] = ((w["p90"] - w["p10"]) / (2 * z90)) ** 2
    g = w.groupby("unique_id").agg(p50_lt=("p50", "sum"), var=("var", "sum")).reset_index()
    g["q_lt"] = np.maximum(g["p50_lt"] + z * np.sqrt(g["var"]), g["p50_lt"])
    return g[["unique_id", "p50_lt", "q_lt"]]


def window_residual_table(cv: pd.DataFrame, panel: pd.DataFrame, lead_weeks: int, levels: list[float],
                          min_n: int = MIN_N) -> pd.DataFrame:
    """Phân vị phần dư tỉ lệ của TỔNG L tuần đầu, theo segment. Trả [segment, q, r, n]."""
    d = add_scale(cv, panel)
    d = d[d["horizon"] <= lead_weeks]
    g = d.groupby(["unique_id", "cutoff"]).agg(segment=("segment", "first"), y=("y", "sum"), yhat=("yhat", "sum"),
                                               scale=("scale", "first"), k=("horizon", "nunique")).reset_index()
    g = g[g["k"] == lead_weeks]
    g["r"] = (g["y"] - g["yhat"]) / (g["scale"] * lead_weeks)
    qs = sorted(set(levels) | {0.5})
    rows = []
    for s in sorted(g["segment"].astype(str).unique()) + ["__all__"]:
        sub = g if s == "__all__" else g[g["segment"].astype(str) == s]
        if s != "__all__" and len(sub) < min_n:
            sub = g
        for q in qs:
            rows.append({"segment": s, "q": q, "r": float(np.quantile(sub["r"], q)), "n": len(sub)})
    return pd.DataFrame(rows)


def recommend(point_fc: pd.DataFrame, weekly: pd.DataFrame, abc: pd.Series, cfg: dict,
              cv: pd.DataFrame | None = None, panel: pd.DataFrame | None = None) -> pd.DataFrame:
    """Bảng định mức đề xuất mỗi mã.

    point_fc: [unique_id, horizon, yhat, segment, scale]  dự báo điểm cấp item (scale như conformal.trailing_scale)
    weekly:   [unique_id, horizon, p10, p25, p50, p75, p90] quantile tuần đã hiệu chỉnh
    abc:      Series index=unique_id -> 'A'/'B'/'C'
    cv, panel: dữ liệu backtest cho 'conformal_window' (thiếu => tự lùi về 'independent_normal').
    """
    lt, sl_map, method = check_params(cfg)
    if method == "conformal_window" and (cv is None or panel is None):
        warnings.warn("thiếu cv/panel: lùi về independent_normal", stacklevel=2)
        method = "independent_normal"
    f = point_fc[point_fc["horizon"] <= lt]
    base = f.groupby("unique_id").agg(yhat_lt=("yhat", "sum"), scale=("scale", "first"), segment=("segment", "first")).reset_index()
    base["abc_class"] = base["unique_id"].map(abc).fillna("C").to_numpy()
    base["service_level"] = base["abc_class"].map(sl_map).fillna(sl_map["C"]).to_numpy()
    base["sum_weekly_p50"] = base["unique_id"].map(weekly[weekly["horizon"] <= lt].groupby("unique_id")["p50"].sum())
    p50, q = [], []
    if method == "conformal_window":
        tab = window_residual_table(cv, panel, lt, sorted(set(base["service_level"])))
        lut = {(r.segment, round(r.q, 4)): r.r for r in tab.itertuples()}
        for r in base.itertuples():
            seg = r.segment if (r.segment, 0.5) in lut else "__all__"
            sc = max(r.scale, SCALE_FLOOR) * lt
            p50.append(max(r.yhat_lt + sc * lut[(seg, 0.5)], 0.0))
            q.append(max(r.yhat_lt + sc * lut[(seg, round(r.service_level, 4))], 0.0))
        base["p50_lt"], base["q_lt"] = p50, q
    elif method == "independent_normal":
        parts = []
        for lvl, grp in base.groupby("service_level"):
            t = independent_normal_total(weekly[weekly["unique_id"].isin(grp["unique_id"])], lvl, lt)
            parts.append(t)
        base = base.merge(pd.concat(parts), on="unique_id")
    else:
        raise ValueError(f"method không hợp lệ: {method}")
    res = [reorder_level(a, b) for a, b in zip(base["p50_lt"], base["q_lt"])]
    base["safety_stock"] = [r[0] for r in res]
    base["reorder_qty"] = [r[1] for r in res]
    base["lead_time_weeks"] = lt
    base["method"] = method
    return base[["unique_id", "segment", "abc_class", "service_level", "lead_time_weeks", "sum_weekly_p50",
                 "p50_lt", "safety_stock", "reorder_qty", "method"]]


def simulate_policy(*args, **kwargs):
    """Mô phỏng ngược: số lần thiếu hàng và tồn trung bình nếu dùng định mức mới so với định mức = KHGH 30 ngày.

    TODO(open): chưa làm được. Cần từ BravoDW/nghiệp vụ:
      - FactInventoryIssue (xuất kho thực theo ngày/mã) để biết nhu cầu thực và thiếu hàng thực;
      - FactOpenInventory (tồn đầu kỳ theo ngày/mã) để mô phỏng tồn;
      - lead time thực theo mã/nhà cung cấp, và lịch sử phiên bản KHGH để dựng "định mức hiện tại".
    Đầu ra mong muốn: bảng so sánh [policy, stockout_events, fill_rate, avg_inventory] theo ABC.
    """
    raise NotImplementedError("TODO(open): cần FactInventoryIssue, FactOpenInventory, lead time thực, lịch sử phiên bản KHGH")
