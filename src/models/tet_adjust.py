"""Điều chỉnh Tết: bọc một Forecaster, nhân dự báo các tuần quanh Tết với hệ số ước lượng CHỈ từ train.

Hệ số cho tuần có độ lệch k (k = 0 là tuần chứa Tết, -1 tuần trước, +1 tuần sau; cấu hình qua `offsets`):
    ratio(năm Tết) = tổng y tuần (Tết + k) / trung bình tổng y các tuần LÂN CẬN KHÔNG-TẾT
    hệ số[k]       = trung vị của ratio qua các năm Tết có trong train
Tuần lân cận không-Tết: cách cửa sổ Tết 2..neighbor_weeks tuần mỗi phía (chừa 1 tuần đệm vì mua dồn trước / bù sau Tết).
Năm Tết chỉ được tính khi tuần đích <= ngày lớn nhất của train và có >= 2 tuần lân cận trong dữ liệu.
Không có năm Tết nào trong train thì hệ số = 1. Hệ số cắt vào [0, max_factor].

"Theo segment hoặc toàn cục": wrapper dùng toàn bộ chuỗi trong train nhận được; muốn theo segment thì bọc riêng
từng segment (run_weekly làm vậy) hoặc truyền `group_of` (unique_id -> nhóm) để tính hệ số theo nhóm.
Không áp cho LightGBM (đã có feature Tết): caller quyết định (xem should_wrap).

Giới hạn đã biết: hệ số phụ thuộc thứ trong tuần của mùng 1 (Tết 2024 rơi thứ 7: tuần chứa Tết = 0,53 sản lượng;
2025 thứ 4 và 2026 thứ 3: tuần chứa Tết = 0). Trung vị theo năm không phân biệt các trường hợp này.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src import config

_W = pd.Timedelta(weeks=1)
DEFAULT_OFFSETS = (-1, 0, 1)
NEIGHBOR_WEEKS = 6
MAX_FACTOR = 3.0


def tet_week_start(tet: pd.Timestamp) -> pd.Timestamp:
    t = pd.Timestamp(tet).normalize()
    return t - pd.Timedelta(days=t.weekday())


def weekly_totals(df: pd.DataFrame) -> pd.Series:
    """Tổng y theo tuần, đủ mọi tuần từ min tới max (tuần thiếu = 0)."""
    s = df.groupby("ds")["y"].sum()
    return s.reindex(pd.date_range(s.index.min(), s.index.max(), freq=config.FREQ), fill_value=0.0)


def factors_from_totals(totals: pd.Series, offsets=DEFAULT_OFFSETS, tet_dates=None,
                        neighbor_weeks: int = NEIGHBOR_WEEKS, max_factor: float = MAX_FACTOR) -> dict[int, float]:
    """Hệ số theo offset từ chuỗi tổng tuần (chỉ chứa dữ liệu <= cutoff). Thiếu bằng chứng => 1.0."""
    offsets = tuple(offsets)
    out = {k: 1.0 for k in offsets}
    if totals is None or len(totals) == 0:
        return out
    lo_off, hi_off = min(offsets), max(offsets)
    near = [*range(lo_off - neighbor_weeks, lo_off - 1), *range(hi_off + 2, hi_off + neighbor_weeks + 1)]
    ratios: dict[int, list[float]] = {k: [] for k in offsets}
    for tet in (tet_dates if tet_dates is not None else config.TET_DATES):
        t0 = tet_week_start(tet)
        base = [totals[t0 + j * _W] for j in near if (t0 + j * _W) in totals.index]
        if len(base) < 2 or np.mean(base) <= 0:
            continue
        for k in offsets:
            d = t0 + k * _W
            if d in totals.index:
                ratios[k].append(float(totals[d]) / float(np.mean(base)))
    for k in offsets:
        if ratios[k]:
            out[k] = float(np.clip(np.median(ratios[k]), 0.0, max_factor))
    return out


def factor_for_dates(ds: pd.Series, factors: dict[int, float], tet_dates=None) -> np.ndarray:
    """Hệ số nhân cho từng ds (1.0 nếu ds không nằm trong cửa sổ quanh Tết nào)."""
    d = pd.DatetimeIndex(pd.to_datetime(ds))
    mult = np.ones(len(d))
    for tet in (tet_dates if tet_dates is not None else config.TET_DATES):
        t0 = tet_week_start(tet)
        k = np.rint((d - t0) / _W).astype(int)
        for off, f in factors.items():
            mult = np.where(k == off, f, mult)
    return mult


def should_wrap(model_name: str) -> bool:
    """LightGBM đã có feature Tết nên không nhân thêm (tránh trừ hai lần)."""
    return not str(model_name).lower().startswith("lgbm")


class TetAdjusted:
    """Wrapper Forecaster: yhat * hệ số Tết ước lượng từ train."""

    def __init__(self, base, offsets=DEFAULT_OFFSETS, tet_dates=None, neighbor_weeks: int = NEIGHBOR_WEEKS,
                 max_factor: float = MAX_FACTOR, group_of: pd.Series | dict | None = None):
        self.base = base
        self.name = f"{base.name}+tet"
        self.offsets = tuple(offsets)
        self.tet_dates = tet_dates
        self.neighbor_weeks = neighbor_weeks
        self.max_factor = max_factor
        self.group_of = None if group_of is None else pd.Series(group_of)
        self.factors_: dict = {}

    def _kw(self) -> dict:
        return dict(offsets=self.offsets, tet_dates=self.tet_dates, neighbor_weeks=self.neighbor_weeks,
                    max_factor=self.max_factor)

    def forecast(self, train: pd.DataFrame, h: int) -> pd.DataFrame:
        out = self.base.forecast(train, h).copy()
        if out.empty:
            return out
        train = train.assign(unique_id=train["unique_id"].astype(str))
        out_id = out["unique_id"].astype(str)
        if self.group_of is None:
            self.factors_ = {None: factors_from_totals(weekly_totals(train), **self._kw())}
            mult = factor_for_dates(out["ds"], self.factors_[None], self.tet_dates)
        else:
            g = train["unique_id"].map(self.group_of)
            self.factors_, mult = {}, np.ones(len(out))
            glob = factors_from_totals(weekly_totals(train), **self._kw())
            og = out_id.map(self.group_of).to_numpy()
            for grp in pd.unique(og[pd.notna(og)]):
                sub = train[g == grp]
                self.factors_[grp] = factors_from_totals(weekly_totals(sub), **self._kw()) if len(sub) else glob
                m = og == grp
                mult[m] = factor_for_dates(out.loc[m, "ds"], self.factors_[grp], self.tet_dates)
        out["yhat"] = np.clip(out["yhat"].to_numpy() * mult, 0, None)
        return out
