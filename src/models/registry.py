"""Registry mô hình: get_forecaster(name, **params) và danh sách ứng viên theo segment.

Segment (config.SEGMENTS) -> ứng viên:
  smooth / erratic       -> Track A (auto_ets, auto_theta, auto_ces, auto_arima, mstl) + Track D
  intermittent / lumpy   -> Track B (croston_opt, tsb, adida, imapa) + Track D
  short                  -> baseline (window_avg_13, naive, ...) không dùng mô hình học
Baseline import lười từ src/models/baselines.py (agent khác viết); thiếu file thì bỏ qua.
C (foundation) và E (automl) tạo được nhưng cần thư viện/GPU: không nằm trong danh sách mặc định.
"""
from __future__ import annotations

import importlib
from typing import Callable

from src.models.ml_global import GlobalLGBMForecaster

BASELINE_NAMES = ["naive", "seasonal_naive", "window_avg_4", "window_avg_13", "zero"]
# tên registry -> spec của baselines.make_baseline (tên trong cv sẽ là Naive, WindowAverage_4, ...)
BASELINE_SPECS = {"naive": "naive", "seasonal_naive": "seasonal_naive", "window_avg_4": "wa4",
                  "window_avg_13": "wa13", "zero": "zero", "khgh": "khgh",
                  # tên hiển thị trong cv (model.name) cũng tra được, để dựng lại phương án đã chọn
                  "Naive": "naive", "SeasonalNaive": "seasonal_naive", "WindowAverage_4": "wa4",
                  "WindowAverage_13": "wa13", "Zero": "zero"}

SEGMENT_CANDIDATES: dict[str, list[str]] = {
    "smooth": ["auto_ets", "auto_theta", "auto_ces", "auto_arima", "mstl", "lgbm_global"],
    "erratic": ["auto_ets", "auto_theta", "auto_ces", "auto_arima", "mstl", "lgbm_global"],
    "intermittent": ["croston_opt", "tsb", "adida", "imapa", "lgbm_global"],
    "lumpy": ["croston_opt", "tsb", "adida", "imapa", "lgbm_global"],
    "short": ["window_avg_13", "naive"],
}


def _tracks() -> dict[str, Callable]:
    from src.models.intermittent import INTERMITTENT_FACTORIES
    from src.models.stats_models import STATS_FACTORIES

    reg: dict[str, Callable] = {**STATS_FACTORIES, **INTERMITTENT_FACTORIES}
    reg["lgbm_global"] = lambda **kw: GlobalLGBMForecaster(**kw)
    # ablation Track D: bỏ feature Tết / bỏ feature tĩnh
    reg["lgbm_no_tet"] = lambda **kw: GlobalLGBMForecaster(**{"name": "lgbm_global_no_tet", "use_tet": False, **kw})
    reg["lgbm_no_static"] = lambda **kw: GlobalLGBMForecaster(
        **{"name": "lgbm_global_no_static", "use_static": False, **kw})

    def _chronos(**kw):
        from src.models.foundation import Chronos2Forecaster
        return Chronos2Forecaster(**kw)

    def _timesfm(**kw):
        from src.models.foundation import TimesFMForecaster
        return TimesFMForecaster(**kw)

    def _ag(**kw):
        from src.models.automl import AutoGluonForecaster
        return AutoGluonForecaster(**kw)

    reg.update({"chronos2": _chronos, "timesfm": _timesfm, "autogluon": _ag})
    return reg


def _baseline_module():
    try:
        return importlib.import_module("src.models.baselines")
    except ImportError:
        return None


def get_forecaster(name: str, **params):
    """Tạo Forecaster theo tên. Baseline lấy từ src/models/baselines.py (nếu có)."""
    reg = _tracks()
    if name in reg:
        return reg[name](**params)
    if name in BASELINE_SPECS:
        mod = _baseline_module()
        if mod is None:
            raise KeyError(f"baseline '{name}' cần src/models/baselines.py (chưa có)")
        return mod.make_baseline(BASELINE_SPECS[name])
    raise KeyError(f"không biết mô hình '{name}'. Có: {sorted(reg) + BASELINE_NAMES}")


def candidates_for(segment: str, include_baselines: bool = True) -> list[str]:
    """Tên ứng viên cho một segment; bỏ baseline nếu baselines.py chưa có."""
    if segment not in SEGMENT_CANDIDATES:
        raise KeyError(f"segment không hợp lệ: {segment}")
    names = SEGMENT_CANDIDATES[segment]
    if not include_baselines:
        names = [n for n in names if n not in BASELINE_NAMES]
    elif _baseline_module() is None:
        names = [n for n in names if n not in BASELINE_NAMES]
    return list(names)
