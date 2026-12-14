import numpy as np
import pandas as pd

from src import config
from src.models.baselines import WindowAverage
from src.models.tet_adjust import TetAdjusted, factors_from_totals, factor_for_dates, should_wrap, tet_week_start

TET = pd.Timestamp("2026-02-17")        # thứ 3; tuần chứa Tết bắt đầu 2026-02-16
T0 = tet_week_start(TET)


def _panel(start, end, dip=None, uid="a"):
    ds = pd.date_range(start, end, freq=config.FREQ)
    y = np.full(len(ds), 100.0)
    for d, f in (dip or {}).items():
        y[list(ds).index(d)] = 100.0 * f
    return pd.DataFrame({"unique_id": uid, "ds": ds, "y": y})


def test_factors_estimated_from_train_only():
    # Tết 2025 (2025-01-29): tuần chứa Tết giảm còn 0,2; tuần sau 0,5; tuần trước 1,5
    t25 = tet_week_start(pd.Timestamp("2025-01-29"))
    dip = {t25 - pd.Timedelta(weeks=1): 1.5, t25: 0.2, t25 + pd.Timedelta(weeks=1): 0.5}
    p = _panel("2024-06-03", "2025-06-30", dip)
    tot = p.groupby("ds")["y"].sum()
    f = factors_from_totals(tot, tet_dates=[pd.Timestamp("2025-01-29")])
    assert np.isclose(f[-1], 1.5) and np.isclose(f[0], 0.2) and np.isclose(f[1], 0.5)


def test_no_tet_year_in_train_gives_one():
    p = _panel("2025-03-03", "2025-12-29")
    f = factors_from_totals(p.groupby("ds")["y"].sum())
    assert f == {-1: 1.0, 0: 1.0, 1: 1.0}


def test_future_tet_not_used():
    # train kết thúc TRƯỚC tuần Tết 2026 => Tết 2026 không đóng góp (không rò rỉ), chỉ dùng Tết 2025
    t25 = tet_week_start(pd.Timestamp("2025-01-29"))
    p = _panel("2024-06-03", "2026-02-09", {t25: 0.4})
    f = factors_from_totals(p.groupby("ds")["y"].sum())
    assert np.isclose(f[0], 0.4)
    p2 = _panel("2024-06-03", "2026-02-09", {t25: 0.4})
    p2.loc[p2["ds"] == T0, "y"] = 0.0          # (không có trong train vì ds > max) -> không đổi
    assert factors_from_totals(p2.groupby("ds")["y"].sum()) == f


def test_wrapper_multiplies_only_tet_weeks():
    t25 = tet_week_start(pd.Timestamp("2025-01-29"))
    p = _panel("2024-06-03", "2026-01-26", {t25: 0.0})
    base = WindowAverage(4)
    out = TetAdjusted(base).forecast(p, 13)
    ref = base.forecast(p, 13)
    m = out.merge(ref, on=["unique_id", "ds"], suffixes=("", "_b"))
    tet_ds = [d for d in m["ds"] if (d - T0) / pd.Timedelta(weeks=1) in (-1.0, 0.0, 1.0)]
    assert len(tet_ds) == 3
    assert (m.loc[m["ds"] == T0, "yhat"] == 0).all()
    other = ~m["ds"].isin(tet_ds)
    assert np.allclose(m.loc[other, "yhat"], m.loc[other, "yhat_b"])
    assert (m["yhat"] >= 0).all()


def test_factor_for_dates_and_should_wrap():
    m = factor_for_dates(pd.Series([T0, T0 + pd.Timedelta(weeks=4)]), {-1: 2.0, 0: 0.5, 1: 0.7})
    assert list(m) == [0.5, 1.0]
    assert not should_wrap("lgbm_global") and should_wrap("auto_ets")
