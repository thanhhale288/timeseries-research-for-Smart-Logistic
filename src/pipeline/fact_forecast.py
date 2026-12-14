"""G7: bảng đầu ra FactForecast (schema theo plan G7).

Ghi vào BravoDW: TODO(open) - chưa biết schema đích và quyền ghi (write_to_bravo).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src import config

COLUMNS = ["run_date", "item_id", "customer_id", "week_start", "horizon_week",
           "p10", "p25", "p50", "p75", "p90", "model_name", "model_version"]
QCOLS = ["p10", "p25", "p50", "p75", "p90"]


class FactForecastError(ValueError):
    pass


def build(q: pd.DataFrame, run_date: pd.Timestamp, model_names: dict[str, str] | pd.Series,
          model_version: str) -> pd.DataFrame:
    """q: [unique_id, ds, horizon, p10..p90] cấp item; model_names: unique_id -> tên mô hình/phương án."""
    out = pd.DataFrame({
        "run_date": pd.Timestamp(run_date).normalize(),
        "item_id": q["unique_id"].astype("int64").to_numpy(),
        "customer_id": -1,                                   # -1 = cấp mã (chưa dự báo theo khách)
        "week_start": pd.to_datetime(q["ds"]).to_numpy(),
        "horizon_week": q["horizon"].astype("int64").to_numpy(),
    })
    for c in QCOLS:
        out[c] = q[c].astype(float).to_numpy()
    out["model_name"] = pd.Series(q["unique_id"].astype(str).to_numpy()).map(dict(model_names)).fillna("unknown").to_numpy()
    out["model_version"] = model_version
    out["customer_id"] = out["customer_id"].astype("int64")
    return out[COLUMNS].sort_values(["item_id", "horizon_week"]).reset_index(drop=True)


def validate(df: pd.DataFrame) -> list[str]:
    """Trả danh sách lỗi schema (rỗng = hợp lệ)."""
    errs: list[str] = []
    if list(df.columns) != COLUMNS:
        return [f"cột sai: {list(df.columns)} != {COLUMNS}"]
    if df.empty:
        return ["bảng rỗng"]
    if df[COLUMNS].isna().any().any():
        errs.append("có giá trị thiếu")
    if not df["horizon_week"].between(1, config.H).all():
        errs.append(f"horizon_week ngoài 1..{config.H}")
    if (df[QCOLS] < 0).any().any():
        errs.append("quantile âm")
    if (np.diff(df[QCOLS].to_numpy(), axis=1) < -1e-9).any():
        errs.append("quantile không đơn điệu p10<=p25<=p50<=p75<=p90")
    if (pd.to_datetime(df["week_start"]).dt.weekday != 0).any():
        errs.append("week_start không phải thứ 2")
    if df.duplicated(["run_date", "item_id", "customer_id", "horizon_week"]).any():
        errs.append("trùng khoá (run_date, item_id, customer_id, horizon_week)")
    for c in ("item_id", "customer_id", "horizon_week"):
        if not pd.api.types.is_integer_dtype(df[c]):
            errs.append(f"{c} phải là số nguyên")
    return errs


def assert_valid(df: pd.DataFrame) -> None:
    errs = validate(df)
    if errs:
        raise FactForecastError("; ".join(errs))


def write(df: pd.DataFrame, out_dir: Path) -> tuple[Path, Path]:
    """Ghi parquet và csv vào out_dir (thường experiments/runs/<run_date>_weekly/; data/ không push)."""
    assert_valid(df)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    pq, cs = out_dir / "fact_forecast.parquet", out_dir / "fact_forecast.csv"
    df.to_parquet(pq, index=False)
    df.to_csv(cs, index=False)
    return pq, cs


def write_to_bravo(df: pd.DataFrame, *args, **kwargs):
    """TODO(open): ghi FactForecast vào BravoDW. Cần: schema/bảng đích, quyền ghi, quy ước ghi đè theo run_date."""
    raise NotImplementedError("TODO(open): cần schema đích và quyền ghi BravoDW")
