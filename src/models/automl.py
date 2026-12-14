"""Track E: AutoGluon-TimeSeries làm mốc "một lệnh fit()" (preset medium).

TODO(open): CHƯA CHẠY THỬ. Cần cài autogluon.timeseries (nặng, kéo torch) và quyết định time_limit.
Import lười; thiếu thư viện => ImportError kèm hướng dẫn.
"""
from __future__ import annotations

import pandas as pd

from src.config import FREQ, QUANTILES, SEED
from src.models.stats_models import densify, finalize


class AutoGluonForecaster:
    def __init__(self, name: str = "autogluon_medium", presets: str = "medium_quality",
                 time_limit: int | None = 600, path: str | None = None):
        self.name, self.presets, self.time_limit, self.path = name, presets, time_limit, path

    def forecast(self, train: pd.DataFrame, h: int) -> pd.DataFrame:
        try:
            from autogluon.timeseries import TimeSeriesDataFrame, TimeSeriesPredictor
        except ImportError as e:
            raise ImportError("Thiếu autogluon.timeseries. Cài: pip install autogluon.timeseries "
                              "(nặng, kéo torch). Xem TODO(open) trong automl.py") from e
        df = densify(train)
        data = TimeSeriesDataFrame.from_data_frame(df, id_column="unique_id", timestamp_column="ds")
        pred = TimeSeriesPredictor(prediction_length=h, target="y", freq=FREQ, eval_metric="WQL",
                                   quantile_levels=QUANTILES, path=self.path, verbosity=0)
        pred.fit(data, presets=self.presets, time_limit=self.time_limit, random_seed=SEED)
        out = pred.predict(data).reset_index().rename(columns={"item_id": "unique_id", "timestamp": "ds", "mean": "yhat"})
        return finalize(out[["unique_id", "ds", "yhat"]], df, h)
