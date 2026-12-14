"""Phân nhóm chuỗi: ADI, CV² (Syntetos–Boylan), ABC, core. Chạy: python -m src.features.segmentation"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src import config

CORE_SHARE = 0.80   # is_core: nhóm mã lớn nhất (theo sản lượng) cộng dồn tới 80% tổng sản lượng
ABC_CUTS = (0.80, 0.95)   # A: 80% giá trị đầu, B: 15% tiếp, C: 5% cuối


def adi_cv2(y: np.ndarray) -> tuple[float, float]:
    """ADI = số tuần / số tuần khác 0; CV² = (std/mean)² trên các tuần khác 0 (std tổng thể, ddof=0)."""
    nz = y[y > 0]
    if len(nz) == 0:
        return float("inf"), float("nan")
    adi = len(y) / len(nz)
    cv2 = float((nz.std() / nz.mean()) ** 2)
    return float(adi), cv2


def classify(n_weeks: int, adi: float, cv2: float) -> str:
    if n_weeks < config.MIN_HISTORY_WEEKS:
        return "short"
    smooth_adi = adi < config.ADI_THRESHOLD
    low_cv = (not np.isnan(cv2)) and cv2 < config.CV2_THRESHOLD
    if smooth_adi:
        return "smooth" if low_cv else "erratic"
    return "intermittent" if low_cv else "lumpy"


def abc_class(value: pd.Series) -> pd.Series:
    """ABC theo giá trị: tỉ trọng cộng dồn TRƯỚC mã đó <80% -> A, <95% -> B, còn lại C."""
    v = value.clip(lower=0)
    order = v.sort_values(ascending=False)
    total = order.sum()
    before = (order.cumsum() - order) / total if total > 0 else order * 0
    cls = pd.Series(np.where(before < ABC_CUTS[0], "A", np.where(before < ABC_CUTS[1], "B", "C")), index=order.index)
    return cls.reindex(value.index)


def segment_series(panel: pd.DataFrame, price: pd.Series | None = None) -> pd.DataFrame:
    """panel [unique_id, ds, y] -> bảng mỗi chuỗi một dòng. price: Series index=unique_id (đơn giá TB) để tính giá trị."""
    rows = []
    for uid, g in panel.groupby("unique_id", sort=True):
        y = g["y"].to_numpy()
        adi, cv2 = adi_cv2(y)
        rows.append({"unique_id": uid, "n_weeks": len(y), "n_nonzero": int((y > 0).sum()), "adi": adi, "cv2": cv2,
                     "total_qty": float(y.sum()), "segment": classify(len(y), adi, cv2)})
    out = pd.DataFrame(rows)
    p = price.reindex(out["unique_id"]).to_numpy() if price is not None else np.ones(len(out))
    out["total_value"] = out["total_qty"] * np.nan_to_num(p)
    out["abc_class"] = abc_class(out.set_index("unique_id")["total_value"]).to_numpy()
    out["is_core"] = mark_core(out["total_qty"])
    return out


def mark_core(qty: pd.Series, share: float = CORE_SHARE) -> pd.Series:
    """True cho các mã lớn nhất mà tỉ trọng cộng dồn TRƯỚC mã đó < share."""
    q = qty.reset_index(drop=True)
    order = q.sort_values(ascending=False)
    total = order.sum()
    before = (order.cumsum() - order) / total if total > 0 else order * 0
    flag = (before < share).reindex(q.index)
    return flag.to_numpy()


def main() -> pd.DataFrame:
    panel = pd.read_parquet(config.PROCESSED_DIR / "panel_item.parquet")
    st = pd.read_parquet(config.PROCESSED_DIR / "static_item.parquet").set_index("unique_id")
    seg = segment_series(panel, st["avg_unit_price"])
    config.TABLES_DIR.mkdir(parents=True, exist_ok=True)
    seg.to_csv(config.TABLES_DIR / "series_segments.csv", index=False)
    print(seg["segment"].value_counts().to_dict(), "core:", int(seg["is_core"].sum()))
    return seg


if __name__ == "__main__":
    main()
