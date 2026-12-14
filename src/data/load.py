"""Đọc 3 file CSV BravoDW (không header, BOM UTF-8, "NULL" = rỗng)."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from src import config

# Tên cột theo docs/data_dictionary.md; cột chưa rõ nghĩa có hậu tố _unk
DELIVERY_COLS = [
    "delivery_date", "customer_id", "customer_code", "customer_name", "item_id", "item_code", "item_name",
    "col7_model_unk", "col8_sub_unk", "col9_zero_unk", "quantity", "unit_price", "amount", "so_number",
    "col14_po_unk", "col15_empty", "col16_empty", "col17_region_unk", "snapshot_ts",
]
ITEM_COLS = [
    "item_id", "group_id", "group_name", "parent_group_id", "parent_group_name", "top_group_id", "top_group_name",
    "item_code", "item_name", "uom", "item_type_id", "item_type_name", "account_code", "account_name",
    "standard_price_unk", "snapshot_ts",
]
CUSTOMER_COLS = [
    "customer_id", "partner_group_id", "partner_group_name", "customer_code", "customer_name", "address",
    "contact_personal", "partner_type", "col8_unk", "col9_unk", "col10_unk", "col11_partner_type2",
    "col12_market_unk", "col13_old_code_unk", "snapshot_ts",
]
DROP_DELIVERY = ["col15_empty", "col16_empty"]   # gần như rỗng
DROP_CUSTOMER = ["contact_personal"]             # email/SĐT: dữ liệu cá nhân, bỏ ngay khi đọc


def _read(path: Path, names: list[str]) -> pd.DataFrame:
    return pd.read_csv(path, header=None, names=names, encoding="utf-8-sig", na_values=["NULL"],
                       keep_default_na=False, low_memory=False, dtype=str).mask(lambda x: x == "")


def _num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce")


def load_delivery_plan(path: Path | None = None) -> pd.DataFrame:
    """KHGH (FactDeliveryPlan). delivery_date -> datetime, số -> float, id -> Int64."""
    df = _read(path or config.RAW_DATA_DIR / "DeliveryPlan.csv", DELIVERY_COLS).drop(columns=DROP_DELIVERY)
    df["delivery_date"] = pd.to_datetime(df["delivery_date"], errors="coerce")
    df["snapshot_ts"] = pd.to_datetime(df["snapshot_ts"], errors="coerce")
    for c in ("customer_id", "item_id"):
        df[c] = _num(df[c]).astype("Int64")
    for c in ("col9_zero_unk", "quantity", "unit_price", "amount"):
        df[c] = _num(df[c])
    return df


def load_dim_item(path: Path | None = None) -> pd.DataFrame:
    df = _read(path or config.RAW_DATA_DIR / "DimItem.csv", ITEM_COLS)
    for c in ("item_id", "group_id", "parent_group_id", "top_group_id", "item_type_id"):
        df[c] = _num(df[c]).astype("Int64")
    df["standard_price_unk"] = _num(df["standard_price_unk"])
    df["snapshot_ts"] = pd.to_datetime(df["snapshot_ts"], errors="coerce")
    return df


def load_dim_customer(path: Path | None = None) -> pd.DataFrame:
    df = _read(path or config.RAW_DATA_DIR / "DimCustomer.csv", CUSTOMER_COLS).drop(columns=DROP_CUSTOMER)
    df["customer_id"] = _num(df["customer_id"]).astype("Int64")
    df["partner_group_id"] = _num(df["partner_group_id"]).astype("Int64")
    df["snapshot_ts"] = pd.to_datetime(df["snapshot_ts"], errors="coerce")
    return df
