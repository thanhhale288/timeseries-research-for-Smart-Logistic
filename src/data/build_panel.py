"""Dựng panel tuần từ DeliveryPlan (chỉ Thành phẩm). Chạy: python -m src.data.build_panel

Rò rỉ: DeliveryPlan là ảnh chụp mới nhất. Lịch sử = KHGH các tuần <= HISTORY_END (tạm coi là sản lượng);
KHGH sau HISTORY_END tách riêng ra future_plan_item.parquet, KHÔNG dùng trong backtest.
TODO(open): chưa có FactInventoryIssue (xuất kho thực) và lịch sử phiên bản KHGH -> y hiện là KHGH, chưa phải nhu cầu thực.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src import config
from src.data.load import load_delivery_plan, load_dim_item
from src.data.validate import validate_delivery_plan
from src.features.segmentation import abc_class

FINISHED_GOODS_ID = 1   # DimItem.item_type_id: 1 = "Thành phẩm" (data_dictionary ghi ngược thứ tự, đã kiểm tra)
FINISHED_GOODS_NAME = "Thành phẩm"


def to_week(d: pd.Series) -> pd.Series:
    """Ngày -> thứ 2 đầu tuần (W-MON)."""
    d = d.dt.normalize()
    return d - pd.to_timedelta(d.dt.weekday, unit="D")


def weekly_panel(df: pd.DataFrame, uid_col: str, end: pd.Timestamp = config.HISTORY_END) -> pd.DataFrame:
    """df[uid_col, ds, quantity] -> panel [unique_id, ds, y], điền 0 từ tuần có phát sinh đầu tiên tới end."""
    g = df[df["ds"] <= end].groupby([uid_col, "ds"], as_index=False)["quantity"].sum()
    first = g.groupby(uid_col)["ds"].min()
    n = ((end - first).dt.days // 7 + 1).to_numpy()
    uid = np.repeat(first.index.to_numpy(), n)
    off = np.concatenate([np.arange(k) for k in n])
    grid = pd.DataFrame({"unique_id": uid, "ds": np.repeat(first.to_numpy(), n) + pd.to_timedelta(off * 7, unit="D")})
    g = g.rename(columns={uid_col: "unique_id", "quantity": "y"})
    out = grid.merge(g, on=["unique_id", "ds"], how="left")
    out["y"] = out["y"].fillna(0.0).clip(lower=0.0)
    out["unique_id"] = out["unique_id"].astype(str)
    return out.sort_values(["unique_id", "ds"]).reset_index(drop=True)


def build(write: bool = True) -> dict[str, pd.DataFrame]:
    raw = load_delivery_plan()
    dim = load_dim_item()
    issues = validate_delivery_plan(raw, dim, strict=True)
    for i in issues:
        print("[validate]", i)
    fg = dim[(dim["item_type_id"] == FINISHED_GOODS_ID)]
    assert (fg["item_type_name"] == FINISHED_GOODS_NAME).all(), "item_type_id=1 không còn là Thành phẩm"
    df = raw.merge(fg[["item_id", "group_id", "parent_group_id", "top_group_id"]], on="item_id", how="inner")
    df = df.dropna(subset=["delivery_date", "quantity"])
    df["ds"] = to_week(df["delivery_date"])
    df["item"] = df["item_id"].astype(str)
    df["item_customer"] = df["item"] + "|" + df["customer_id"].astype(str)
    df["group"] = df["group_id"].astype(str)
    df["total"] = "TOTAL"

    out = {
        "panel_item": weekly_panel(df, "item"),
        "panel_item_customer": weekly_panel(df, "item_customer"),
        "panel_group": weekly_panel(df, "group"),
        "panel_total": weekly_panel(df, "total"),
    }
    fut = df[df["ds"] > config.HISTORY_END].groupby(["item", "ds"], as_index=False)["quantity"].sum()
    out["future_plan_item"] = fut.rename(columns={"item": "unique_id", "quantity": "plan_qty"})

    hist = df[df["ds"] <= config.HISTORY_END]
    by_cust = hist.groupby(["item", "customer_id"])["quantity"].sum().reset_index()
    tot = by_cust.groupby("item")["quantity"].transform("sum")
    by_cust["share"] = by_cust["quantity"] / tot.where(tot > 0)
    main = by_cust.sort_values(["item", "quantity"], ascending=[True, False]).drop_duplicates("item")
    agg = hist.groupby("item").agg(qty=("quantity", "sum"), amt=("amount", "sum"))
    meta = df.drop_duplicates("item").set_index("item")[["group_id", "parent_group_id", "top_group_id"]]
    st = meta.join(agg, how="inner").join(main.set_index("item")[["customer_id", "share"]])
    st["avg_unit_price"] = st["amt"] / st["qty"].where(st["qty"] > 0)
    st["abc_class"] = abc_class(st["qty"] * st["avg_unit_price"].fillna(0))
    st = st.rename(columns={"customer_id": "main_customer_id", "share": "main_customer_share"})
    st = st.reset_index().rename(columns={"item": "unique_id"})
    out["static_item"] = st[["unique_id", "group_id", "parent_group_id", "top_group_id", "main_customer_id",
                             "main_customer_share", "avg_unit_price", "abc_class"]]
    out["hierarchy_item"] = out["static_item"][["unique_id", "group_id"]].copy()
    out["hierarchy_item"]["group_id"] = out["hierarchy_item"]["group_id"].astype(str)   # khớp unique_id của panel_group

    if write:
        config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        for k, v in out.items():
            v.to_parquet(config.PROCESSED_DIR / f"{k}.parquet", index=False)
            print(f"{k}: {v.shape}")
    return out


if __name__ == "__main__":
    build()
