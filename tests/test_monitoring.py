import numpy as np
import pandas as pd

from src.monitoring import monitor as mo
from src.pipeline import fact_forecast as ff


def _fact(run="2026-12-14", yhat=10.0, n=40):
    ws = pd.Timestamp("2026-12-07")
    f = pd.DataFrame({"run_date": pd.Timestamp(run), "item_id": np.arange(1, n + 1), "customer_id": -1, "week_start": ws,
                      "horizon_week": 1, "p10": 1.0, "p25": 2.0, "p50": yhat, "p75": yhat + 1, "p90": yhat + 2,
                      "model_name": "m", "model_version": "v"})
    return f


def test_compare_actuals_wape_bias():
    f = _fact()
    panel = pd.DataFrame({"unique_id": f.item_id.astype(str), "ds": pd.Timestamp("2026-12-07"), "y": 5.0})
    seg = pd.DataFrame({"unique_id": f.item_id.astype(str), "segment": "smooth"})
    m = mo.compare_actuals(f, panel, seg)
    r = m[m.segment == "smooth"].iloc[0]
    assert r.wape == 1.0 and r.bias_pct == 1.0 and r.n_rows == 40       # |10-5|/5
    assert (m.segment == "all").any()


def test_alerts_wape_and_schema():
    met = pd.DataFrame([{"run_date": "r", "segment": "smooth", "n_rows": 100, "wape": 0.7},
                        {"run_date": "r", "segment": "lumpy", "n_rows": 100, "wape": 0.5},
                        {"run_date": "r", "segment": "short", "n_rows": 5, "wape": 9.0}])
    base = {"smooth": 0.5, "lumpy": 0.5, "short": 0.5}
    al = mo.check_alerts(met, base)
    assert len(al) == 1 and "smooth" in al[0]                  # 0.7 > 0.65; lumpy 0.5 ok; short ít mẫu
    bad = _fact().drop(columns=["p90"])
    assert any(a.startswith("SCHEMA") for a in mo.check_alerts(met.iloc[:0], base, fact_latest=bad))
    assert ff.validate(_fact()) == []


def test_baseline_wape_reads_selection(tmp_path):
    p = tmp_path / "ms.csv"
    pd.DataFrame({"segment": ["smooth"], "cv_wape": [0.4]}).to_csv(p, index=False)
    assert mo.baseline_wape(p) == {"smooth": 0.4}


def test_load_prev_runs_merges_yhat(tmp_path):
    d = tmp_path / "20261214_weekly"
    d.mkdir()
    f = _fact(n=3)
    f.to_parquet(d / "fact_forecast.parquet")
    pd.DataFrame({"unique_id": ["1", "2", "3"], "ds": pd.Timestamp("2026-12-07"), "yhat": [7.0, 8.0, 9.0]}).to_parquet(d / "forecast_point.parquet")
    prev = mo.load_prev_runs(tmp_path)
    assert prev["yhat"].tolist() == [7.0, 8.0, 9.0]
