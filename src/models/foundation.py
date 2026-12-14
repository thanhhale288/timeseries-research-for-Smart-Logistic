"""Track C: mô hình nền zero-shot (Chronos-2, TimesFM).

TODO(open): CHƯA CHẠY THỬ, cần GPU và cài thư viện (torch, chronos-forecasting / timesfm).
Adapter viết theo API đã biết, có thể cần chỉnh khi chạy thật. Import lười: thiếu thư viện =>
ImportError kèm hướng dẫn. Không cài torch trong bản thô.
Context length cấu hình được (plan: thử 512 và 1024; dữ liệu tuần ~150 điểm nên thực tế bị
giới hạn bởi độ dài lịch sử). 'timesfm-3' trong plan: đặt model_id qua tham số khi biết đúng tên.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import FREQ
from src.models.stats_models import densify, finalize


class Chronos2Forecaster:
    def __init__(self, model_id: str = "amazon/chronos-2", context_length: int = 512,
                 device_map: str = "cuda", name: str | None = None):
        self.model_id, self.context_length, self.device_map = model_id, context_length, device_map
        self.name = name or f"chronos2_ctx{context_length}"
        self._pipe = None

    def _load(self):
        if self._pipe is None:
            try:
                from chronos import Chronos2Pipeline
            except ImportError as e:
                raise ImportError("Thiếu chronos-forecasting (và torch). Cài: pip install 'chronos-forecasting>=2.0' "
                                  "(cần GPU). Xem TODO(open) trong foundation.py") from e
            self._pipe = Chronos2Pipeline.from_pretrained(self.model_id, device_map=self.device_map)
        return self._pipe

    def forecast(self, train: pd.DataFrame, h: int) -> pd.DataFrame:
        pipe = self._load()
        df = densify(train)
        df = df.groupby("unique_id", group_keys=False).tail(self.context_length)
        ctx = df.rename(columns={"unique_id": "id", "ds": "timestamp", "y": "target"})
        pred = pipe.predict_df(ctx, prediction_length=h, quantile_levels=[0.5],
                               id_column="id", timestamp_column="timestamp", target="target")
        # predict_df trả cột 'predictions' (trung bình) và '0.5' (median); dùng median làm điểm
        col = "0.5" if "0.5" in pred.columns else "predictions"
        out = pred.rename(columns={"id": "unique_id", "timestamp": "ds", col: "yhat"})
        return finalize(out[["unique_id", "ds", "yhat"]], df, h)


class TimesFMForecaster:
    def __init__(self, model_id: str = "google/timesfm-2.5-200m-pytorch", context_length: int = 512,
                 name: str | None = None):
        self.model_id, self.context_length = model_id, context_length
        self.name = name or f"timesfm_ctx{context_length}"
        self._model = None
        self._h = None

    def _load(self, h: int):
        if self._model is None or self._h != h:
            try:
                import timesfm
            except ImportError as e:
                raise ImportError("Thiếu timesfm (và torch). Cài: pip install timesfm[torch] (cần GPU). "
                                  "Xem TODO(open) trong foundation.py") from e
            m = timesfm.TimesFM_2p5_200M_torch.from_pretrained(self.model_id)
            m.compile(timesfm.ForecastConfig(max_context=self.context_length, max_horizon=h,
                                             normalize_inputs=True, infer_is_positive=True,
                                             fix_quantile_crossing=True))
            self._model, self._h = m, h
        return self._model

    def forecast(self, train: pd.DataFrame, h: int) -> pd.DataFrame:
        model = self._load(h)
        df = densify(train)
        ids, series = [], []
        for uid, sub in df.groupby("unique_id", sort=True):
            ids.append(uid)
            series.append(sub.sort_values("ds")["y"].to_numpy(dtype=float)[-self.context_length:])
        point, _ = model.forecast(horizon=h, inputs=series)
        point = np.asarray(point)[:, :h]
        last = df.groupby("unique_id")["ds"].max()
        rows = [(u, last[u] + pd.Timedelta(days=7 * (k + 1)), point[i, k]) for i, u in enumerate(ids) for k in range(h)]
        return finalize(pd.DataFrame(rows, columns=["unique_id", "ds", "yhat"]), df, h)
