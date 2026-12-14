"""Bảng lịch tuần W-MON: Tết, ngày làm việc (lịch VN)."""
from __future__ import annotations

import pandas as pd

from src import config

START, END = "2024-01-01", "2027-12-31"
FIXED_HOLIDAYS = [(1, 1), (4, 30), (5, 1), (9, 2)]   # dương lịch
# Giỗ tổ Hùng Vương (10/3 âm lịch), dương lịch. 2024, 2025: đã biết; 2026-04-26 là Chủ nhật.
# TODO(open): 2027 chưa chắc ngày dương lịch -> để trống; cần xác nhận lịch nghỉ chính thức.
HUNG_KINGS = [pd.Timestamp(d) for d in ("2024-04-18", "2025-04-07", "2026-04-26")]
# TODO(open): ngày làm bù/ngày nghỉ bù theo thông báo từng năm: chưa có nguồn, chưa đưa vào.
TET_BEFORE, TET_AFTER = 2, 4   # kỳ nghỉ Tết: từ 2 ngày trước tới 4 ngày sau mùng 1


def _monday(d: pd.Timestamp) -> pd.Timestamp:
    return (d - pd.Timedelta(days=d.weekday())).normalize()


def holiday_days(years: range) -> set[pd.Timestamp]:
    days = {pd.Timestamp(y, m, d) for y in years for m, d in FIXED_HOLIDAYS}
    days |= {d for d in HUNG_KINGS if d.year in years}
    for t in config.TET_DATES:
        days |= set(pd.date_range(t - pd.Timedelta(days=TET_BEFORE), t + pd.Timedelta(days=TET_AFTER)))
    return days


def build_calendar(start: str = START, end: str = END) -> pd.DataFrame:
    weeks = pd.date_range(start, end, freq=config.FREQ)
    tet_weeks = [_monday(t) for t in config.TET_DATES]
    hol = holiday_days(range(weeks[0].year, weeks[-1].year + 1))
    rows = []
    for w in weeks:
        diffs = [int((w - tw).days // 7) for tw in tet_weeks]
        wt = min(diffs, key=abs)
        days = pd.date_range(w, periods=6)   # T2..T7
        rows.append({
            "week_start": w,
            "is_tet_week": int(w in tet_weeks),
            "weeks_to_tet": wt,              # âm = trước Tết, dương = sau Tết
            "tet_window": int(abs(wt) <= 2),
            "week_of_year": int(w.isocalendar().week),
            "month": w.month,
            "working_days": sum(d not in hol for d in days),
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    cal = build_calendar()
    print(cal.shape)
    print(cal[cal.tet_window == 1].head(12).to_string())
