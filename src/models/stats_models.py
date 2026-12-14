"""Track A: thống kê tự động (statsforecast) trên dữ liệu tuần.

Brainstorm & chọn (dữ liệu tuần ~150 điểm, mùa vụ năm 52):
- AutoETS / AutoTheta / AutoCES: season_length=1 (không mùa vụ). Với ~150 điểm, ETS mùa 52 vừa
  chậm vừa ước lượng 52 trạng thái mùa từ 2-3 chu kỳ => quá tham số. CES/ETS của statsforecast
  cũng không hợp với season rất dài.
- AutoARIMA: season_length=1 (ARIMA mùa 52 rất chậm, bộ nhớ lớn).
- MSTL: season_length=52, trend_forecaster=AutoETS không mùa vụ. Cần >= 2 chu kỳ (104 tuần);
  chuỗi ngắn hơn rơi về fallback.
- Mùa vụ/Tết được các mô hình ML (Track D) gánh bằng feature lịch; Track A là mốc thống kê thuần.
- Chuỗi quá ngắn hoặc mô hình trả NaN => fallback = trung bình 13 tuần cuối.
Thời gian đo thật: xem báo cáo cuối của build (panel giả 300 chuỗi x 150 tuần, h=13).

Mỗi forecast() fit lại từ đầu trên train. Trả [unique_id, ds, yhat], yhat >= 0.
"""
from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd

from src import config
from src.config import FREQ, SEASON_LENGTH

WEEK = pd.Timedelta(days=7)


def densify(train: pd.DataFrame) -> pd.DataFrame:
    """Điền 0 cho tuần thiếu nằm GIỮA đầu và cuối của từng chuỗi (panel thưa -> dày)."""
    df = train[["unique_id", "ds", "y"]].sort_values(["unique_id", "ds"]).reset_index(drop=True)
    g = df.groupby("unique_id")["ds"]
    span = ((g.max() - g.min()) / WEEK).round().astype(int) + 1
    if (span == g.size()).all():
        return df
    parts = []
    for uid, sub in df.groupby("unique_id", sort=True):
        idx = pd.date_range(sub["ds"].min(), sub["ds"].max(), freq=FREQ)
        s = sub.set_index("ds")["y"].reindex(idx, fill_value=0.0)
        parts.append(pd.DataFrame({"unique_id": uid, "ds": idx, "y": s.to_numpy()}))
    return pd.concat(parts, ignore_index=True)


def future_dates(train: pd.DataFrame, h: int) -> pd.DataFrame:
    """Khung [unique_id, ds] h tuần kế tiếp sau ds lớn nhất của từng chuỗi."""
    last = train.groupby("unique_id")["ds"].max().sort_index()
    rows = [(u, d + WEEK * k) for u, d in last.items() for k in range(1, h + 1)]
    return pd.DataFrame(rows, columns=["unique_id", "ds"])


def fallback_mean(train: pd.DataFrame, h: int, window: int = 13) -> pd.DataFrame:
    """Dự báo phẳng = trung bình `window` tuần cuối. Dùng cho chuỗi ngắn/mô hình lỗi."""
    fut = future_dates(train, h)
    m = (train.sort_values("ds").groupby("unique_id")["y"].apply(lambda s: s.tail(window).mean()))
    fut["yhat"] = fut["unique_id"].map(m).astype(float)
    return fut


def finalize(pred: pd.DataFrame, train: pd.DataFrame, h: int) -> pd.DataFrame:
    """Chuẩn hoá đầu ra: đủ mọi chuỗi x h, NaN -> fallback, clip >= 0."""
    fut = future_dates(train, h)
    out = fut.merge(pred[["unique_id", "ds", "yhat"]], on=["unique_id", "ds"], how="left")
    fb = fallback_mean(train, h)[["unique_id", "ds", "yhat"]].rename(columns={"yhat": "fb"})
    out = out.merge(fb, on=["unique_id", "ds"], how="left")
    out["yhat"] = out["yhat"].astype(float)
    out["yhat"] = out["yhat"].where(np.isfinite(out["yhat"]), out["fb"]).fillna(0.0).clip(lower=0.0)
    return out[["unique_id", "ds", "yhat"]].reset_index(drop=True)


class StatsForecaster:
    """Bao 1 mô hình statsforecast thành Forecaster. `factory` tạo mô hình mới mỗi lần fit."""

    def __init__(self, name: str, factory: Callable[[], object], min_len: int = 8, n_jobs: int | None = None):
        self.name = name
        self.factory = factory
        self.min_len = min_len
        self.n_jobs = n_jobs          # None => config.N_JOBS lúc fit

    def forecast(self, train: pd.DataFrame, h: int) -> pd.DataFrame:
        from statsforecast import StatsForecast

        df = densify(train)
        lens = df.groupby("unique_id")["y"].transform("size")
        ok = df[lens >= self.min_len]
        pred = pd.DataFrame(columns=["unique_id", "ds", "yhat"])
        if len(ok):
            model = self.factory()
            sf = StatsForecast(models=[model], freq=FREQ, n_jobs=config.N_JOBS if self.n_jobs is None else self.n_jobs)
            res = sf.forecast(df=ok, h=h)
            if "unique_id" not in res.columns:   # statsforecast 2.x trả unique_id là cột; bản cũ là index
                res = res.reset_index()
            col = [c for c in res.columns if c not in ("unique_id", "ds")][0]
            pred = res.rename(columns={col: "yhat"})
        return finalize(pred, df, h)


def auto_ets(**kw) -> StatsForecaster:
    from statsforecast.models import AutoETS
    return StatsForecaster("auto_ets", lambda: AutoETS(season_length=1), **kw)


def auto_arima(**kw) -> StatsForecaster:
    from statsforecast.models import AutoARIMA
    return StatsForecaster("auto_arima", lambda: AutoARIMA(season_length=1), min_len=13, **kw)


def auto_theta(**kw) -> StatsForecaster:
    from statsforecast.models import AutoTheta
    return StatsForecaster("auto_theta", lambda: AutoTheta(season_length=1), min_len=8, **kw)


def auto_ces(**kw) -> StatsForecaster:
    from statsforecast.models import AutoCES
    return StatsForecaster("auto_ces", lambda: AutoCES(season_length=1), min_len=8, **kw)


def mstl(season_length: int = SEASON_LENGTH, **kw) -> StatsForecaster:
    """MSTL mùa 52 + xu hướng AutoETS. Cần >= 2 chu kỳ lịch sử."""
    from statsforecast.models import MSTL, AutoETS
    return StatsForecaster(
        "mstl",
        lambda: MSTL(season_length=season_length, trend_forecaster=AutoETS(model="ZZN", season_length=1)),
        min_len=2 * season_length,
        **kw,
    )


STATS_FACTORIES = {
    "auto_ets": auto_ets,
    "auto_arima": auto_arima,
    "auto_theta": auto_theta,
    "auto_ces": auto_ces,
    "mstl": mstl,
}
