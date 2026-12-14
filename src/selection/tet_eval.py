"""Đánh giá điều chỉnh Tết bằng cách áp HẬU KỲ lên cv (tương đương chạy wrapper TetAdjusted, không fit lại).

Với mỗi cutoff c: hệ số tính từ panel ds <= c (theo segment: tổng y của các chuỗi trong segment), nhân vào yhat của
các mô hình thành phần KHÔNG phải LightGBM, rồi ghép lại theo model_selection.csv. So WAPE có/không điều chỉnh trên:
  - tet2026: các cutoff mà cửa sổ dự báo phủ tuần Tết 2026 (backtest.cutoff_info)
  - tet_weeks: chỉ các dòng ds trong cửa sổ Tết (offsets) của mọi cutoff
  - all: mọi cutoff
Ghi reports/tables/tet_adjust_eval.csv. Cột enable = giảm WAPE ở tet2026 và không tệ hơn ở all (tol 0,5% tương đối).

Chạy: python -m src.selection.tet_eval --config experiments/configs/round1_item.yaml
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from src import config
from src.evaluation import backtest, metrics
from src.evaluation.run_round import load_inputs, split_holdout
from src.models import tet_adjust as T
from src.selection.select import latest_run_dir

TOL_ALL = 0.005


def factor_table(panel: pd.DataFrame, segs: pd.DataFrame, cutoffs, offsets) -> dict:
    """{(cutoff, segment): {offset: hệ số}} — chỉ dùng ds <= cutoff."""
    seg_of = segs.set_index("unique_id")["segment"]
    p = panel.assign(segment=panel["unique_id"].map(seg_of))
    out = {}
    for c in cutoffs:
        tr = p[p["ds"] <= c]
        for seg, g in tr.groupby("segment"):
            out[(c, seg)] = T.factors_from_totals(T.weekly_totals(g), offsets=offsets)
    return out


def selected_yhat(cv: pd.DataFrame, sel: pd.DataFrame, seg_of: pd.Series, factors: dict | None, offsets) -> pd.DataFrame:
    """cv_selected [unique_id, ds, cutoff, horizon, segment, y, yhat]; factors=None => không điều chỉnh."""
    parts = []
    for r in sel.itertuples():
        models = r.models.split(";")
        w = np.array([float(x) for x in r.weights.split(";")])
        ids = set(seg_of.index[seg_of == r.segment])
        sub = cv[cv["unique_id"].isin(ids) & cv["model"].isin(models)]
        wide = sub.pivot_table(index=["unique_id", "ds", "cutoff", "horizon", "y"], columns="model", values="yhat",
                               aggfunc="first")[models].dropna().reset_index()
        if factors is not None:
            for m in models:
                if not T.should_wrap(m):
                    continue
                mult = np.ones(len(wide))
                for c, idx in wide.groupby("cutoff").groups.items():
                    f = factors.get((c, r.segment))
                    if f:
                        mult[wide.index.get_indexer(idx)] = T.factor_for_dates(wide.loc[idx, "ds"], f)
                wide[m] = wide[m] * mult
        wide["yhat"] = np.clip(wide[models].to_numpy() @ w, 0, None)
        parts.append(wide[["unique_id", "ds", "cutoff", "horizon", "y", "yhat"]].assign(segment=r.segment))
    return pd.concat(parts, ignore_index=True)


def evaluate(cv: pd.DataFrame, sel: pd.DataFrame, panel: pd.DataFrame, segs: pd.DataFrame,
             offsets=T.DEFAULT_OFFSETS) -> pd.DataFrame:
    cuts = sorted(cv["cutoff"].unique())
    seg_of = segs.set_index("unique_id")["segment"]
    fac = factor_table(panel, segs, cuts, offsets)
    base = selected_yhat(cv, sel, seg_of, None, offsets)
    adj = selected_yhat(cv, sel, seg_of, fac, offsets)
    key = ["unique_id", "ds", "cutoff"]
    m = base.merge(adj[key + ["yhat"]], on=key, suffixes=("", "_tet"))
    info = backtest.cutoff_info([pd.Timestamp(c) for c in cuts], int(cv["horizon"].max()))
    tet26 = set(info.loc[info["tet"] == "2026-02-17", "cutoff"])
    in_win = np.zeros(len(m), dtype=bool)
    for tet in config.TET_DATES:
        t0 = T.tet_week_start(tet)
        k = np.rint((m["ds"] - t0) / pd.Timedelta(weeks=1)).astype(int)
        in_win |= k.isin(list(offsets)).to_numpy()
    windows = {"tet2026": m[m["cutoff"].isin(tet26)], "tet_weeks": m[in_win], "all": m}
    rows = []
    for wname, d in windows.items():
        for seg, g in [("all", d), *d.groupby("segment")]:
            if g.empty:
                continue
            wb, wt = metrics.wape(g["y"], g["yhat"]), metrics.wape(g["y"], g["yhat_tet"])
            rows.append({"window": wname, "segment": seg, "n_rows": len(g), "n_cutoffs": g["cutoff"].nunique(),
                         "wape_base": wb, "wape_tet": wt, "wape_delta_rel": (wt - wb) / wb if wb else np.nan,
                         "bias_base": metrics.bias_pct(g["y"], g["yhat"]),
                         "bias_tet": metrics.bias_pct(g["y"], g["yhat_tet"])})
    out = pd.DataFrame(rows)
    piv = out.pivot(index="segment", columns="window", values="wape_delta_rel")
    en = {s: bool(piv.loc[s, "tet2026"] < 0 and piv.loc[s, "all"] <= TOL_ALL) for s in piv.index
          if pd.notna(piv.loc[s].get("tet2026"))}
    out["enable"] = out["segment"].map(en)
    fl = pd.DataFrame([{"cutoff": c, "segment": s, **{f"f{k}": v for k, v in f.items()}} for (c, s), f in fac.items()])
    fl.to_csv(config.TABLES_DIR / "tet_adjust_factors.csv", index=False)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    a = ap.parse_args()
    cfg = yaml.safe_load(Path(a.config).read_text())
    run_dir = latest_run_dir(cfg["name"])
    cv = pd.read_parquet(run_dir / "cv.parquet")
    panel, segs = load_inputs(cfg)
    train, _, _ = split_holdout(panel, pd.Timestamp(cfg.get("history_end", config.HISTORY_END)), cfg.get("holdout_weeks", 13))
    sel = pd.read_csv(config.TABLES_DIR / "model_selection.csv", dtype=str)
    sel = sel[sel["segment"].isin(set(cv["unique_id"].map(segs.set_index("unique_id")["segment"])))]
    out = evaluate(cv, sel, train, segs, tuple((cfg.get("tet_adjust") or {}).get("offsets", T.DEFAULT_OFFSETS)))
    out.to_csv(config.TABLES_DIR / "tet_adjust_eval.csv", index=False)
    print(out.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
