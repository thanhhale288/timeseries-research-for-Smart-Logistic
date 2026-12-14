import numpy as np
import pandas as pd
import pytest

from src.probabilistic import conformal as cf
from src.probabilistic import safety_stock as ss


def _fake_cv(n_series=40, n_cut=8, seed=0):
    rng = np.random.default_rng(seed)
    rows, panel = [], []
    cuts = pd.date_range("2026-01-05", periods=n_cut, freq="28D")
    for i in range(n_series):
        lvl = 10 ** rng.uniform(0, 3)
        seg = "smooth" if i % 2 else "lumpy"
        panel.append(pd.DataFrame({"unique_id": str(i), "ds": pd.date_range("2025-01-06", periods=80, freq="W-MON"), "y": lvl}))
        for c in cuts:
            for h in range(1, 14):
                y = max(rng.normal(lvl, 0.3 * lvl), 0)
                rows.append((str(i), c + pd.Timedelta(weeks=h), c, h, seg, y, lvl))
    cv = pd.DataFrame(rows, columns=["unique_id", "ds", "cutoff", "horizon", "segment", "y", "yhat"])
    return cv, pd.concat(panel)


def test_buckets():
    assert cf.horizon_bucket(pd.Series([1, 4, 5, 9, 10, 13])).tolist() == ["1-4", "1-4", "5-9", "5-9", "10-13", "10-13"]


def test_conformal_monotone_nonneg_and_coverage():
    cv, panel = _fake_cv()
    res = cf.split_evaluate(cv, panel)
    all_ = res[(res.segment == "all") & (res.horizon_bucket == "all")].iloc[0]
    assert 0.85 <= all_.cov_p90 <= 0.95
    assert all_.pinball <= all_.pinball_uncal
    d = cf.add_scale(cv, panel)
    tab = cf.fit_conformal(d, min_n=20)
    out = cf.apply_conformal(d, tab)
    q = out[cf.QCOLS].to_numpy()
    assert (q >= 0).all() and (np.diff(q, axis=1) >= 0).all()


def test_conformal_zero_series_stays_nonneg():
    cv, panel = _fake_cv(4)
    cv["y"] = 0.0
    d = cf.add_scale(cv, panel)
    out = cf.apply_conformal(d, cf.fit_conformal(d, min_n=5))
    assert (out[cf.QCOLS].to_numpy() >= 0).all()


def test_reorder_level_by_hand():
    assert ss.reorder_level(100.0, 130.0) == (30.0, 130.0)
    assert ss.reorder_level(100.0, 90.0) == (0.0, 100.0)    # quantile < P50 => không âm


def test_independent_normal_by_hand():
    # 4 tuần, mỗi tuần p50=10, p10=5, p90=15 -> sigma_tuần = 10/(2*1.28155) ; sigma_tổng = 2*sigma_tuần
    w = pd.DataFrame({"unique_id": "a", "horizon": [1, 2, 3, 4, 5], "p10": 5.0, "p50": 10.0, "p90": 15.0})
    r = ss.independent_normal_total(w, 0.95, 4).iloc[0]
    sig = 2 * 10 / (2 * 1.2815515655)
    assert r.p50_lt == 40.0
    assert r.q_lt == pytest.approx(40 + 1.6448536 * sig, rel=1e-4)


def test_lead_time_required():
    with pytest.raises(ValueError, match="TODO\\(open\\)"):
        ss.check_params({"safety_stock": {}})
    with pytest.raises(ValueError):
        ss.check_params({"safety_stock": {"lead_time_weeks": 20}})


def test_recommend_conformal_window_and_service_levels():
    cv, panel = _fake_cv(30)
    last = pd.Timestamp("2026-11-30")
    rows = []
    for i in range(30):
        for h in range(1, 14):
            rows.append((str(i), h, panel[panel.unique_id == str(i)].y.iloc[0], "smooth" if i % 2 else "lumpy"))
    pf = pd.DataFrame(rows, columns=["unique_id", "horizon", "yhat", "segment"])
    pf["scale"] = pf["yhat"]
    for c, k in zip(cf.QCOLS, [0.8, 0.9, 1.0, 1.1, 1.2]):
        pf[c] = pf["yhat"] * k
    abc = pd.Series({str(i): "A" if i < 10 else "C" for i in range(30)})
    cfg = {"safety_stock": {"lead_time_weeks": 4, "lead_time_is_placeholder": False, "service_level": {"A": 0.95, "C": 0.8}}}
    out = ss.recommend(pf, pf, abc, cfg, cv=cv, panel=panel)
    assert len(out) == 30 and (out.safety_stock >= 0).all()
    assert np.allclose(out.reorder_qty, out.p50_lt + out.safety_stock)
    # mức phục vụ cao hơn => tồn an toàn tương đối lớn hơn
    rel = (out.safety_stock / out.p50_lt).groupby(out.abc_class).mean()
    assert rel["A"] > rel["C"]


def test_simulate_policy_is_stub():
    with pytest.raises(NotImplementedError):
        ss.simulate_policy()
