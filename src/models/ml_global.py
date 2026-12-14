"""Track D: một mô hình LightGBM toàn cục cho mọi chuỗi (mlforecast).

Chọn:
- Dự báo ĐỆ QUY (recursive), không direct: 1 mô hình duy nhất, fit nhanh gấp ~13 lần direct
  (13 mô hình), phù hợp bản thô và backtest nhiều cửa sổ. Đánh đổi: sai số tích luỹ ở tầm xa
  và rolling feature dùng giá trị dự báo. TODO(open): so sánh direct (max_horizon=13) nếu cần.
- Objective mặc định 'tweedie' (dữ liệu nhiều 0, không âm, lệch phải); cho phép 'l2'.
- Chuẩn hoá theo từng chuỗi: y / trung bình 52 tuần cuối (feature không phụ thuộc quy mô; nhân
  lại khi trả về). Tắt bằng scale=False.
- dropna=False: giữ các dòng đầu chuỗi có lag NaN (LightGBM xử lý NaN) để không mất 52 tuần/chuỗi.
- Cờ ablation: use_tet=False (bỏ Tết), use_static=False (bỏ static).
- Seed cố định (config.SEED), n_jobs=config.N_JOBS (mặc định 4) trong LightGBM; seed cố định.
- KHGH tương lai đã biết (known_plan): CHƯA làm, xem TODO(open) bên dưới.
Mỗi forecast() fit lại từ đầu.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src import config
from src.config import FREQ, SEED
from src.features import ml_features as F
from src.models.stats_models import densify, finalize, future_dates


class GlobalLGBMForecaster:
    def __init__(
        self,
        name: str = "lgbm_global",
        objective: str = "tweedie",
        use_tet: bool = True,
        use_static: bool = True,
        static_path: str | None = None,
        scale: bool = True,
        known_plan=None,
        n_estimators: int = 300,
        learning_rate: float = 0.05,
        num_leaves: int = 31,
        min_child_samples: int = 20,
        tweedie_variance_power: float = 1.5,
        n_jobs: int | None = None,
    ):
        if known_plan is not None:
            # TODO(open): dùng KHGH đã biết cho các tuần tới làm feature (giả thuyết chính của plan G1.2/G4-D).
            # Lý do chưa làm: DeliveryPlan là ảnh chụp MỚI NHẤT, không có lịch sử phiên bản KHGH
            # tại từng ngày cắt => dùng KHGH tuần sau cutoff trong backtest là rò rỉ.
            # Cần: bảng phiên bản KHGH (plan_version_date, unique_id, ds, plan_qty) từ phía BravoDW.
            raise NotImplementedError("known_plan: thiếu lịch sử phiên bản KHGH, xem TODO(open) trong ml_global.py")
        self.name = name
        self.objective = objective
        self.use_tet = use_tet
        self.use_static = use_static
        self.static_path = static_path or F.STATIC_PATH
        self.scale = scale
        self.params = dict(n_estimators=n_estimators, learning_rate=learning_rate, num_leaves=num_leaves,
                           min_child_samples=min_child_samples,
                           n_jobs=config.N_JOBS if n_jobs is None else n_jobs)
        if objective == "tweedie":
            self.params["tweedie_variance_power"] = tweedie_variance_power

    def _scales(self, df: pd.DataFrame) -> pd.Series:
        s = df.sort_values("ds").groupby("unique_id")["y"].apply(lambda x: x.tail(52).mean())
        return s.where(s > 0, 1.0).fillna(1.0)

    def forecast(self, train: pd.DataFrame, h: int) -> pd.DataFrame:
        from lightgbm import LGBMRegressor
        from mlforecast import MLForecast

        df = densify(train)
        sc = self._scales(df) if self.scale else pd.Series(1.0, index=df["unique_id"].unique())
        df["y"] = df["y"] / df["unique_id"].map(sc)

        df = F.add_calendar(df, self.use_tet)
        static_cols: list[str] = []
        if self.use_static:
            df, static_cols = F.attach_static(df, F.load_static(self.static_path))
        cal = F.calendar_cols(self.use_tet)

        model = LGBMRegressor(objective=self.objective, random_state=SEED, verbose=-1, **self.params)
        mlf = MLForecast(models={self.name: model}, freq=FREQ, lags=F.LAGS, lag_transforms=F.lag_transforms())
        mlf.fit(df[["unique_id", "ds", "y"] + cal + static_cols], static_features=static_cols, dropna=False)

        X = F.add_calendar(future_dates(df, h), self.use_tet)[["unique_id", "ds"] + cal]
        pred = mlf.predict(h, X_df=X).rename(columns={self.name: "yhat"})
        pred["yhat"] = pred["yhat"].to_numpy() * pred["unique_id"].map(sc).to_numpy()
        return finalize(pred, df, h)
