"""Feature cho Track D (LightGBM toàn cục, mlforecast).

Quy tắc chống rò rỉ: feature của tuần t chỉ phụ thuộc y <= t-1.
- lags (1,2,3,4,8,13,26,52) và rolling mean/std (4, 13 tuần) tính TRÊN lag1 (mlforecast
  lag_transforms={1: [...]}) => dịch 1 bước.
- Lịch Tết là ngoại sinh biết trước nên tính được cho cả tương lai.
- Static (group_id, parent_group_id, main_customer_id, abc_class...) đọc từ
  data/processed/static_item.parquet nếu có.
- KHGH tương lai: CHƯA dùng (TODO(open), xem ml_global.py).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src.config import PROCESSED_DIR, TET_DATES

LAGS = [1, 2, 3, 4, 8, 13, 26, 52]
ROLL_WINDOWS = [4, 13]
STATIC_PATH = PROCESSED_DIR / "static_item.parquet"
STATIC_COLS = ["group_id", "parent_group_id", "main_customer_id", "abc_class"]
TET_COLS = ["is_tet_week", "weeks_to_tet", "tet_window"]
DATE_COLS = ["week_of_year", "month"]
TET_CLIP = 26          # weeks_to_tet kẹp trong +-26 tuần
TET_WINDOW_WEEKS = (-2, 3)   # cửa sổ quanh Tết (tuần so với Tết): 2 tuần trước tới 3 tuần sau


def lag_transforms() -> dict:
    """Rolling mean/std trên lag1 (không nhìn y hiện tại)."""
    from mlforecast.lag_transforms import RollingMean, RollingStd

    tr = []
    for w in ROLL_WINDOWS:
        tr += [RollingMean(window_size=w), RollingStd(window_size=w)]
    return {1: tr}


def tet_features(ds: pd.Series | pd.DatetimeIndex, tet_dates=TET_DATES) -> pd.DataFrame:
    """is_tet_week, weeks_to_tet (>0: Tết sắp tới; <0: đã qua), tet_window (0/1).

    ds là thứ 2 đầu tuần. Tết gần nhất theo |khoảng cách|. Ngoài danh sách TET_DATES thì dùng
    Tết gần nhất trong danh sách (TODO(open): bổ sung lịch Tết từ 2028 và trước 2024).
    """
    d = pd.DatetimeIndex(pd.to_datetime(ds))
    tet = pd.DatetimeIndex(sorted(tet_dates))
    diff_days = (tet.values[None, :] - d.values[:, None]) / np.timedelta64(1, "D")   # (n, k)
    wk = np.floor(diff_days / 7)           # tuần chứa Tết => 0
    nearest = np.abs(wk).argmin(axis=1)
    w = wk[np.arange(len(d)), nearest]
    out = pd.DataFrame({
        "is_tet_week": (w == 0).astype("int8"),
        "weeks_to_tet": np.clip(w, -TET_CLIP, TET_CLIP).astype("int16"),
        "tet_window": ((w >= TET_WINDOW_WEEKS[0]) & (w <= TET_WINDOW_WEEKS[1])).astype("int8"),
    })
    return out


def date_features(ds: pd.Series | pd.DatetimeIndex) -> pd.DataFrame:
    d = pd.DatetimeIndex(pd.to_datetime(ds))
    return pd.DataFrame({"week_of_year": d.isocalendar().week.to_numpy().astype("int16"),
                         "month": d.month.to_numpy().astype("int8")})


def add_calendar(df: pd.DataFrame, use_tet: bool = True) -> pd.DataFrame:
    """Thêm cột lịch (week_of_year, month, [Tết]) theo cột ds. Biết trước nên dùng cho cả tương lai."""
    parts = [date_features(df["ds"])]
    if use_tet:
        parts.append(tet_features(df["ds"]))
    cal = pd.concat(parts, axis=1)
    cal.index = df.index
    return pd.concat([df, cal], axis=1)


def calendar_cols(use_tet: bool = True) -> list[str]:
    return DATE_COLS + (TET_COLS if use_tet else [])


def load_static(path: Path | str = STATIC_PATH, cols: list[str] | None = None) -> pd.DataFrame | None:
    """Đọc static theo item; trả None nếu file chưa có. Kết quả index theo item_id (str)."""
    p = Path(path)
    if not p.exists():
        return None
    s = pd.read_parquet(p)
    if "item_id" not in s.columns:
        # build_panel ghi cột 'unique_id' (RangeIndex vô nghĩa); chỉ dùng index khi không có cột đó
        s = s.rename(columns={"unique_id": "item_id"}) if "unique_id" in s.columns else s.reset_index(names="item_id")
    s["item_id"] = s["item_id"].astype(str)
    keep = [c for c in (cols or STATIC_COLS) if c in s.columns]
    return s[["item_id"] + keep].drop_duplicates("item_id").set_index("item_id") if keep else None


def attach_static(df: pd.DataFrame, static: pd.DataFrame | None) -> tuple[pd.DataFrame, list[str]]:
    """Gắn static (theo phần item_id của unique_id) và mã hoá số nguyên; chưa thấy => -1."""
    if static is None or static.empty:
        return df, []
    item = df["unique_id"].astype(str).str.split("|", n=1).str[0]
    out = df.copy()
    cols = list(static.columns)
    for c in cols:
        v = item.map(static[c])
        if v.dtype == object or str(v.dtype) == "category" or str(v.dtype).startswith("string"):
            v = v.astype("category").cat.codes.astype("int32")   # LƯU Ý: mã theo từng lần gọi; ổn với train+future cùng map
        out[c] = pd.to_numeric(v, errors="coerce").fillna(-1).astype("int64")
    return out, cols
