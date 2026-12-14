import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent))
from test_models_fixtures import check_forecast, make_panel

from src.config import FREQ, TET_DATES
from src.features import ml_features as F
from src.models.ml_global import GlobalLGBMForecaster

H = 13


@pytest.fixture(scope="module")
def panel():
    return make_panel(n_series=10, n_weeks=110)


@pytest.mark.parametrize("kw", [{}, {"objective": "l2"}, {"use_tet": False}, {"use_static": False, "scale": False}])
def test_forecast_contract(panel, kw):
    m = GlobalLGBMForecaster(n_estimators=30, **kw)
    check_forecast(panel, m.forecast(panel, H), H)


def test_deterministic(panel):
    a = GlobalLGBMForecaster(n_estimators=30).forecast(panel, H)
    b = GlobalLGBMForecaster(n_estimators=30).forecast(panel, H)
    pd.testing.assert_frame_equal(a, b)


def test_known_plan_not_implemented():
    with pytest.raises(NotImplementedError):
        GlobalLGBMForecaster(known_plan=True)


def test_static_features_used(tmp_path, panel):
    ids = panel["unique_id"].unique()
    st = pd.DataFrame({"item_id": ids, "group_id": range(len(ids)), "abc_class": list("ABABABABAB")})
    p = tmp_path / "static.parquet"
    st.to_parquet(p)
    m = GlobalLGBMForecaster(n_estimators=30, static_path=str(p))
    check_forecast(panel, m.forecast(panel, H), H)


def test_tet_features():
    ds = pd.DatetimeIndex(pd.date_range("2026-01-05", periods=10, freq=FREQ))   # Tết 2026-02-17 (thứ 3)
    f = F.tet_features(ds)
    tet_week = pd.Timestamp("2026-02-16")
    assert f.loc[list(ds).index(tet_week), "is_tet_week"] == 1
    assert f["is_tet_week"].sum() == 1
    assert f.loc[list(ds).index(tet_week), "weeks_to_tet"] == 0
    assert f.loc[0, "weeks_to_tet"] == 6 and f.loc[0, "tet_window"] == 0
    assert f.loc[list(ds).index(pd.Timestamp("2026-02-09")), "tet_window"] == 1


def test_no_future_leak():
    """Đổi y ở tuần cuối không được làm đổi feature của bất kỳ dòng nào (feature tuần t chỉ dùng y <= t-1)."""
    from mlforecast import MLForecast

    p = make_panel(n_series=3, n_weeks=80)
    p = F.add_calendar(p)
    p2 = p.copy()
    last = p["ds"].max()
    p2.loc[p2["ds"] == last, "y"] += 12345.0
    cols = F.calendar_cols()

    def feats(d):
        mlf = MLForecast(models={}, freq=FREQ, lags=F.LAGS, lag_transforms=F.lag_transforms())
        return mlf.preprocess(d[["unique_id", "ds", "y"] + cols], static_features=[], dropna=False)

    a, b = feats(p), feats(p2)
    fc = [c for c in a.columns if c not in ("unique_id", "ds", "y")]
    pd.testing.assert_frame_equal(a[["unique_id", "ds"] + fc], b[["unique_id", "ds"] + fc])
    # kiểm tra mạnh hơn: đổi y tại tuần t thì feature của tuần t giữ nguyên, tuần t+1 thì đổi
    mid = sorted(p["ds"].unique())[40]
    p3 = p.copy()
    p3.loc[p3["ds"] == mid, "y"] += 999.0
    c = feats(p3)
    same = a["ds"] <= mid
    np.testing.assert_allclose(a.loc[same, fc].to_numpy(float), c.loc[same, fc].to_numpy(float), equal_nan=True)
    assert not np.allclose(a.loc[a["ds"] == mid + pd.Timedelta(weeks=1), "lag1"], c.loc[c["ds"] == mid + pd.Timedelta(weeks=1), "lag1"])
