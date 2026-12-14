import json

import numpy as np
import pandas as pd
import pytest

from src import config
from src.pipeline import fact_forecast as ff
from src.pipeline import run_weekly as rw


def _q(n_items=3):
    rows = []
    for i in range(n_items):
        for h in range(1, 14):
            rows.append((str(100 + i), config.HISTORY_END + pd.Timedelta(weeks=h), h, 1.0, 2.0, 3.0, 4.0, 5.0))
    return pd.DataFrame(rows, columns=["unique_id", "ds", "horizon", "p10", "p25", "p50", "p75", "p90"])


def test_fact_forecast_schema(tmp_path):
    f = ff.build(_q(), pd.Timestamp("2026-12-14"), {"100": "m1"}, "v1")
    assert list(f.columns) == ff.COLUMNS and ff.validate(f) == []
    assert (f.customer_id == -1).all() and f.model_name.iloc[0] == "m1" and f.loc[f.item_id == 101, "model_name"].iloc[0] == "unknown"
    pq, cs = ff.write(f, tmp_path / "x")
    assert pq.exists() and cs.exists()
    bad = f.copy(); bad.loc[0, "p50"] = 99.0
    assert any("đơn điệu" in e for e in ff.validate(bad))
    assert ff.validate(f.drop(columns=["p90"]))
    with pytest.raises(ff.FactForecastError):
        ff.assert_valid(bad)
    with pytest.raises(NotImplementedError):
        ff.write_to_bravo(f)


def test_plan_for_segment_variants():
    sel = pd.DataFrame([
        {"segment": "smooth", "method": "weighted", "models": "a;b", "weights": "3;1"},
        {"segment": "lumpy", "method": "mean", "models": "a;b", "weights": None},
        {"segment": "short", "method": "single", "models": "a", "weights": None},
    ])
    assert rw.plan_for_segment(sel, "smooth", "fb") == ("weighted", ["a", "b"], [0.75, 0.25])
    assert rw.plan_for_segment(sel, "lumpy", "fb")[2] == [0.5, 0.5]
    assert rw.plan_for_segment(sel, "erratic", "fb") == ("single", ["fb"], [1.0])
    assert rw.plan_for_segment(None, "x", "fb")[1] == ["fb"]


def test_canonical_name():
    assert rw.canonical_name("WindowAverage_4") == "window_avg_4"
    assert rw.canonical_name("SeasonalNaive") == "seasonal_naive"


def _fake_world(n=14, weeks=70):
    end = config.HISTORY_END
    ds = pd.date_range(end=end, periods=weeks, freq="W-MON")
    rng = np.random.default_rng(1)
    rows = []
    for i in range(n):
        lvl = 50 * (i + 1)
        y = rng.poisson(lvl, weeks).astype(float) * (rng.random(weeks) > (0.0 if i < 8 else 0.7))
        rows.append(pd.DataFrame({"unique_id": str(1000 + i), "ds": ds, "y": y}))
    panel = pd.concat(rows, ignore_index=True)
    hier = pd.DataFrame({"unique_id": [str(1000 + i) for i in range(n)], "group_id": [str(i % 3) for i in range(n)]})
    plan = pd.DataFrame({"unique_id": ["1000", "1001"], "ds": [end + pd.Timedelta(weeks=1), end + pd.Timedelta(weeks=2)],
                         "plan_qty": [1e6, 10.0]})
    static = pd.DataFrame({"unique_id": hier["unique_id"], "avg_unit_price": 1000.0})
    return {"panel_item": panel, "hierarchy_item": hier, "future_plan_item": plan, "static_item": static}


def _cv_from_panel(panel):
    """cv giả: yhat = trung bình 4 tuần trước cutoff."""
    rows = []
    wide = panel.pivot(index="ds", columns="unique_id", values="y")
    for cut in wide.index[-40::4][:-3]:
        hist = wide.loc[:cut].tail(4).mean()
        for h in range(1, 14):
            d = cut + pd.Timedelta(weeks=h)
            if d in wide.index:
                for u in wide.columns:
                    rows.append((u, d, cut, h, wide.loc[d, u], hist[u]))
    return pd.DataFrame(rows, columns=["unique_id", "ds", "cutoff", "horizon", "y", "yhat"])


def test_run_weekly_end_to_end(tmp_path, monkeypatch):
    world = _fake_world()
    cv = _cv_from_panel(world["panel_item"])
    cv_path = tmp_path / "cv_selected.parquet"
    cv.assign(model="WindowAverage_4").to_parquet(cv_path)       # có cột model -> test đường fallback_cv_path
    sel = tmp_path / "model_selection.csv"
    pd.DataFrame([{"segment": s, "method": "mean", "models": "window_avg_4;window_avg_13", "weights": ""}
                  for s in ("smooth", "erratic", "intermittent", "lumpy", "short")]).to_csv(sel, index=False)
    cfg = {"output_root": str(tmp_path / "runs"), "h": 13, "model_selection_path": str(sel),
           "cv_selected_path": str(tmp_path / "khong_co.parquet"), "fallback_cv_path": str(cv_path),
           "fallback_model": "window_avg_4", "conformal_min_n": 20,
           "safety_stock": {"lead_time_weeks": 4, "lead_time_is_placeholder": False, "service_level": {"A": 0.95, "B": 0.9, "C": 0.9}}}
    out = rw.run(cfg, "2026-12-14", builder=lambda: world)
    assert out.name == "20261214_weekly"
    fact = pd.read_parquet(out / "fact_forecast.parquet")
    assert len(fact) == 14 * 13 and ff.validate(fact) == []
    assert fact["week_start"].min() == config.HISTORY_END + pd.Timedelta(weeks=1)
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert m["n_series"] == 14 and m["model_selection_sha"] and "pandas" in m["libs"]
    assert any("fallback" in n for n in m["notes"])
    agg = pd.read_parquet(out / "forecast_aggregate.parquet")
    pt = pd.read_parquet(out / "forecast_point.parquet")
    tot = agg[agg.unique_id == "TOTAL"].sort_values("horizon")["yhat"].to_numpy()      # bottom-up khớp tổng item
    assert np.allclose(tot, pt.groupby("horizon")["yhat"].sum().sort_index().to_numpy())
    # MAJOR 4 (QA): p50 cộng dồn khớp: tổng item = tổng group = TOTAL, từng tuần
    it_p50 = fact.groupby("week_start")["p50"].sum().to_numpy()
    grp_p50 = agg[agg.unique_id.str.startswith("G:")].groupby("ds")["p50"].sum().sort_index().to_numpy()
    tot_p50 = agg[agg.unique_id == "TOTAL"].sort_values("ds")["p50"].to_numpy()
    assert np.allclose(it_p50, grp_p50) and np.allclose(it_p50, tot_p50)
    assert "p50_own" in agg.columns
    assert (np.diff(agg[ff.QCOLS].to_numpy(), axis=1) >= -1e-9).all()
    cmp_ = pd.read_csv(out / "comparison_vs_khgh.csv", dtype={"unique_id": str})
    r = cmp_[cmp_.unique_id == "1000"].iloc[0]
    assert r.khgh_30n == 1e6 and r.demand_qty_30n == max(r.khgh_30n, r.p50_30n)
    assert (out / "safety_stock.csv").exists()


def test_run_weekly_stops_on_leaky_panel(tmp_path):
    world = _fake_world()
    world["panel_item"]["ds"] = world["panel_item"]["ds"] + pd.Timedelta(weeks=3)
    with pytest.raises(rw.PipelineError):
        rw.run({"output_root": str(tmp_path)}, "2026-12-14", builder=lambda: world)


def test_missing_raw_inputs_stops_early(tmp_path):
    with pytest.raises(rw.PipelineError, match="thiếu file"):
        rw.run({"raw_data_dir": str(tmp_path), "output_root": str(tmp_path)}, "2026-12-14")
