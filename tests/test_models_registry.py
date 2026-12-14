import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from test_models_fixtures import check_forecast, make_panel

from src.config import SEGMENTS
from src.models.registry import SEGMENT_CANDIDATES, candidates_for, get_forecaster


def test_candidates_cover_segments():
    for s in SEGMENTS:
        assert candidates_for(s) is not None
    assert "lgbm_global" in candidates_for("lumpy") and "tsb" in candidates_for("lumpy")


def test_get_forecaster_and_run():
    p = make_panel(n_series=3, n_weeks=60)
    for n in ("auto_theta", "tsb"):
        check_forecast(p, get_forecaster(n, n_jobs=1).forecast(p, 13), 13)
    check_forecast(p, get_forecaster("lgbm_global", n_estimators=20).forecast(p, 13), 13)


def test_unknown_and_missing_libs():
    with pytest.raises(KeyError):
        get_forecaster("nope")
    p = make_panel(n_series=2, n_weeks=30)
    for n in ("chronos2", "timesfm", "autogluon"):
        try:
            get_forecaster(n).forecast(p, 13)
        except ImportError as e:
            assert "Cài" in str(e)
        except Exception:
            pass   # nếu thư viện đã cài mà không có GPU/weights, chấp nhận lỗi khác
