"""Kiểm tra chất lượng DeliveryPlan. strict=True: raise SchemaError ngay khi schema sai (dừng sớm)."""
from __future__ import annotations

import pandas as pd

from src.data.load import DELIVERY_COLS, DROP_DELIVERY

EXPECTED_COLS = [c for c in DELIVERY_COLS if c not in DROP_DELIVERY]
KEY_COLS = ["delivery_date", "customer_id", "item_id", "so_number", "quantity", "unit_price"]


class SchemaError(ValueError):
    """Bravo đổi cấu trúc export (thiếu/thừa cột, sai kiểu)."""


def check_schema(df: pd.DataFrame) -> list[str]:
    issues = []
    missing = [c for c in EXPECTED_COLS if c not in df.columns]
    extra = [c for c in df.columns if c not in EXPECTED_COLS]
    if missing:
        issues.append(f"schema: thiếu cột {missing}")
    if extra:
        issues.append(f"schema: thừa cột {extra}")
    if not missing:
        if not pd.api.types.is_datetime64_any_dtype(df["delivery_date"]):
            issues.append("schema: delivery_date không phải datetime")
        for c in ("quantity", "unit_price", "amount"):
            if not pd.api.types.is_numeric_dtype(df[c]):
                issues.append(f"schema: {c} không phải số")
    return issues


def validate_delivery_plan(df: pd.DataFrame, dim_item: pd.DataFrame | None = None,
                           dim_customer: pd.DataFrame | None = None, strict: bool = False,
                           amount_tol: float = 0.01) -> list[str]:
    """Trả list mô tả vấn đề (rỗng = sạch). strict: schema sai thì raise SchemaError."""
    issues = check_schema(df)
    if issues and strict:
        raise SchemaError("; ".join(issues))
    if any(i.startswith("schema: thiếu") or i.startswith("schema:") and "không phải" in i for i in issues):
        return issues  # schema hỏng, không kiểm tiếp
    n = len(df)
    bad_date = int(df["delivery_date"].isna().sum())
    if bad_date:
        issues.append(f"ngày không hợp lệ/rỗng: {bad_date}/{n} dòng")
    for c in ("quantity", "unit_price", "amount"):
        neg = int((df[c] < 0).sum())
        if neg:
            issues.append(f"{c} âm: {neg} dòng")
        nul = int(df[c].isna().sum())
        if nul:
            issues.append(f"{c} rỗng: {nul} dòng")
    dup = int(df.duplicated().sum())
    if dup:
        issues.append(f"dòng trùng hoàn toàn: {dup}")
    key_dup = int(df.duplicated(subset=[c for c in KEY_COLS if c in df.columns]).sum())
    if key_dup:
        issues.append(f"trùng theo khoá (ngày, khách, mã, SO, SL, giá): {key_dup}")
    calc = df["quantity"] * df["unit_price"]
    rel = (calc - df["amount"]).abs() / df["amount"].abs().clip(lower=1)
    mism = int((rel > amount_tol).sum())
    if mism:
        issues.append(f"quantity*unit_price lệch amount > {amount_tol:.0%}: {mism} dòng")
    if dim_item is not None:
        miss = int((~df["item_id"].isin(dim_item["item_id"])).sum())
        if miss:
            issues.append(f"item_id không có trong DimItem: {miss} dòng")
    if dim_customer is not None:
        miss = int((~df["customer_id"].isin(dim_customer["customer_id"])).sum())
        if miss:
            issues.append(f"customer_id không có trong DimCustomer: {miss} dòng")
    return issues


if __name__ == "__main__":
    from src.data.load import load_delivery_plan, load_dim_customer, load_dim_item

    for i in validate_delivery_plan(load_delivery_plan(), load_dim_item(), load_dim_customer()) or ["sạch"]:
        print("-", i)
