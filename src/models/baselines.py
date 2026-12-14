"""Baseline Forecaster (numpy, vector hoá theo chuỗi). Tuân thủ giao thức src.config.Forecaster."""
from __future__ import annotations

import numpy as np
import pandas as pd

_WEEK = np.timedelta64(7, "D")


def _series_arrays(train: pd.DataFrame):
    """Sinh (unique_id, ds_cuối, mảng y liên tục theo tuần). Tuần thiếu giữa chuỗi điền 0."""
    df = train.sort_values(["unique_id", "ds"])
    for uid, g in df.groupby("unique_id", sort=True):
        ds = g["ds"].values.astype("datetime64[ns]")
        idx = ((ds - ds[0]) / _WEEK).astype(int)
        arr = np.zeros(idx[-1] + 1)
        arr[idx] = g["y"].to_numpy(dtype=float)
        yield uid, ds[-1], arr


def _assemble(rows_uid, rows_last, preds: list[np.ndarray], h: int) -> pd.DataFrame:
    n = len(rows_uid)
    if n == 0:
        return pd.DataFrame(columns=["unique_id", "ds", "yhat"])
    last = np.array(rows_last, dtype="datetime64[ns]")
    ds = (last[:, None] + _WEEK * np.arange(1, h + 1)[None, :]).ravel()
    yhat = np.clip(np.vstack(preds), 0, None).ravel()
    return pd.DataFrame({"unique_id": np.repeat(rows_uid, h), "ds": ds, "yhat": yhat})


class _Base:
    name = "base"

    def _point(self, arr: np.ndarray, h: int) -> np.ndarray:  # pragma: no cover
        raise NotImplementedError

    def forecast(self, train: pd.DataFrame, h: int) -> pd.DataFrame:
        uids, lasts, preds = [], [], []
        for uid, last, arr in _series_arrays(train):
            uids.append(uid)
            lasts.append(last)
            preds.append(self._point(arr, h))
        return _assemble(uids, lasts, preds, h)


class Naive(_Base):
    name = "Naive"

    def _point(self, arr, h):
        return np.full(h, arr[-1])


class SeasonalNaive(_Base):
    """Lặp lại giá trị cùng tuần năm trước; lịch sử < season thì rơi về Naive."""

    def __init__(self, season: int = 52):
        self.season = season
        self.name = "SeasonalNaive"

    def _point(self, arr, h):
        s = self.season
        if len(arr) < s:
            return np.full(h, arr[-1])
        return arr[len(arr) - s + (np.arange(h) % s)]


class WindowAverage(_Base):
    def __init__(self, window: int):
        self.window = window
        self.name = f"WindowAverage_{window}"

    def _point(self, arr, h):
        return np.full(h, arr[-self.window:].mean())


class Zero(_Base):
    """Mốc cho chuỗi gián đoạn: luôn dự báo 0."""

    name = "Zero"

    def _point(self, arr, h):
        return np.zeros(h)


class KhghAsForecast:
    """Dùng KHGH (kế hoạch giao hàng) làm dự báo.

    TODO(open): cần lịch sử phiên bản KHGH (plan G1 mục 2) từ chủ dữ liệu BravoDW.
    DeliveryPlan hiện chỉ là ảnh chụp mới nhất; dùng nó trong backtest sẽ rò rỉ (kết quả đẹp giả).
    """

    name = "KhghAsForecast"

    def forecast(self, train: pd.DataFrame, h: int) -> pd.DataFrame:
        raise NotImplementedError(
            "TODO(open): cần lịch sử phiên bản KHGH (plan G1 mục 2); "
            "dùng ảnh chụp hiện tại sẽ rò rỉ (backtest đẹp giả)."
        )


def make_baseline(spec: str):
    """Tạo baseline từ tên cấu hình: naive, seasonal_naive, wa4, wa13, zero, khgh."""
    table = {
        "naive": Naive,
        "seasonal_naive": SeasonalNaive,
        "wa4": lambda: WindowAverage(4),
        "wa13": lambda: WindowAverage(13),
        "zero": Zero,
        "khgh": KhghAsForecast,
    }
    if spec not in table:
        raise ValueError(f"baseline không biết: {spec}; có: {sorted(table)}")
    return table[spec]()
