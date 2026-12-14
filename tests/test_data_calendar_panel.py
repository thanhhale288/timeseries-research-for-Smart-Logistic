import pandas as pd

from src import config
from src.data.build_panel import to_week, weekly_panel
from src.features.calendar import build_calendar


def test_tet_week_2026():
    cal = build_calendar().set_index("week_start")
    r = cal.loc["2026-02-16"]
    assert r.is_tet_week == 1 and r.weeks_to_tet == 0 and r.tet_window == 1
    assert cal.loc["2026-02-09", "weeks_to_tet"] == -1
    assert cal.loc["2026-02-16", "working_days"] < 3
    assert cal.loc["2026-06-01", "working_days"] == 6
    assert cal.loc["2026-04-27", "working_days"] == 4   # 30/4 và 1/5 cùng tuần
    assert cal.index.is_monotonic_increasing and cal.index.max() >= pd.Timestamp("2027-12-01")


def test_weekly_panel_no_future_no_gaps():
    df = pd.DataFrame({
        "k": ["a", "a", "a", "b"],
        "delivery_date": pd.to_datetime(["2026-10-07", "2026-11-04", "2026-12-09", "2026-11-18"]),
        "quantity": [5.0, 3.0, 99.0, 1.0],
    })
    df["ds"] = to_week(df["delivery_date"])
    p = weekly_panel(df, "k")
    assert (p["ds"] <= config.HISTORY_END).all()
    for _, g in p.groupby("unique_id"):
        assert (g["ds"].diff().dropna() == pd.Timedelta(days=7)).all()
        assert g["ds"].max() == config.HISTORY_END
    a = p[p.unique_id == "a"]
    assert a["y"].sum() == 8 and (a["ds"].dt.weekday == 0).all()
    assert a["ds"].min() == pd.Timestamp("2026-10-05")
