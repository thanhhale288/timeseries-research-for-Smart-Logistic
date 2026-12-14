import pandas as pd
import pytest

from src.data import load
from src.data.validate import SchemaError, validate_delivery_plan


def test_load_column_names_and_drops(tmp_path):
    d = tmp_path / "d.csv"
    row = ["2026-08-28", "1", "KH1", "A", "5", "I1", "n", "NULL", "", "0.0000", "100", "10", "1000", "SO1", "NULL", "", "", "",
           "2026-12-08 16:00:03.13"]
    d.write_text(",".join(row) + "\n", encoding="utf-8-sig")   # có BOM như file thật
    df = load.load_delivery_plan(d)
    assert "col15_empty" not in df.columns and len(df.columns) == 17
    assert df.loc[0, "quantity"] == 100 and df.loc[0, "delivery_date"] == pd.Timestamp("2026-08-28")
    assert pd.isna(df.loc[0, "col7_model_unk"])

    c = tmp_path / "c.csv"
    c.write_text("1,-1,NULL,KH1,Cty,addr,a@b.com,Tổ chức,,,,,NULL,X,2026-12-08 16:00:01\n", encoding="utf-8-sig")
    cust = load.load_dim_customer(c)
    assert "contact_personal" not in cust.columns
    assert not cust.astype(str).apply(lambda s: s.str.contains("a@b.com")).any().any()


def _good() -> pd.DataFrame:
    return pd.DataFrame({
        "delivery_date": pd.to_datetime(["2026-01-05", "2026-01-06"]), "customer_id": [1, 1], "customer_code": ["a"] * 2,
        "customer_name": ["a"] * 2, "item_id": [5, 6], "item_code": ["x"] * 2, "item_name": ["x"] * 2,
        "col7_model_unk": [None] * 2, "col8_sub_unk": [None] * 2, "col9_zero_unk": [0.0] * 2,
        "quantity": [10.0, 5.0], "unit_price": [2.0, 2.0], "amount": [20.0, 10.0], "so_number": ["s1", "s2"],
        "col14_po_unk": [None] * 2, "col17_region_unk": [None] * 2, "snapshot_ts": pd.to_datetime(["2026-12-08"] * 2),
    })


def test_validate_clean():
    assert validate_delivery_plan(_good()) == []


def test_validate_detects_problems():
    df = _good()
    df.loc[0, "quantity"] = -1
    df.loc[1, "amount"] = 999
    df.loc[1, "delivery_date"] = pd.NaT
    df = pd.concat([df, df.iloc[[0]]])
    dim = pd.DataFrame({"item_id": [5]})
    msg = " | ".join(validate_delivery_plan(df, dim_item=dim))
    for k in ("quantity âm", "ngày không hợp lệ", "trùng hoàn toàn", "lệch amount", "DimItem"):
        assert k in msg


def test_validate_strict_schema():
    with pytest.raises(SchemaError):
        validate_delivery_plan(_good().drop(columns=["quantity"]), strict=True)
