import numpy as np
import pandas as pd

from src.selection import ensemble, select


def _cv(models: dict[str, callable], seg_ids=("a", "b"), n=40, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for u in seg_ids:
        for k in range(n):
            y = float(rng.integers(5, 15))
            for m, f in models.items():
                rows.append({"unique_id": u, "ds": pd.Timestamp("2026-01-05") + pd.Timedelta(weeks=k % 8),
                             "cutoff": pd.Timestamp("2026-01-05") - pd.Timedelta(weeks=k // 8 + 1),
                             "horizon": k % 8 + 1, "model": m, "y": y, "yhat": f(y, rng)})
    return pd.DataFrame(rows)


def _segs(seg="smooth"):
    return pd.DataFrame({"unique_id": ["a", "b"], "segment": [seg, seg], "is_core": [True, True]})


def test_select_picks_lowest_wape():
    cv = _cv({"good": lambda y, r: y * 1.05, "bad": lambda y, r: y * 2.0})
    sel, cv_sel = select.select_all(cv, _segs())
    row = sel.iloc[0]
    assert row["best_single_model"] == "good"
    assert list(sel.columns) == select.SELECTION_COLUMNS
    assert set(cv_sel.columns) == set(select.SELECTED_COLUMNS)
    assert (cv_sel["segment"] == "smooth").all()


def test_not_selectable_excluded():
    cv = _cv({"Zero": lambda y, r: y, "real": lambda y, r: y * 1.5})
    sel, _ = select.select_all(cv, _segs(), not_selectable=["Zero"])
    assert sel.iloc[0]["models"] == "real"


def test_ensemble_kept_only_when_it_wins():
    # hai mô hình sai ngược chiều => trung bình thắng
    cv = _cv({"hi": lambda y, r: y * 1.3, "lo": lambda y, r: y * 0.7})
    sel, cv_sel = select.select_all(cv, _segs())
    assert sel.iloc[0]["method"] in ("mean", "weighted")
    assert sel.iloc[0]["cv_wape"] < sel.iloc[0]["best_single_wape"]
    assert len(sel.iloc[0]["models"].split(";")) == len(sel.iloc[0]["weights"].split(";"))
    # một mô hình hoàn hảo => ensemble không thắng, giữ single
    cv2 = _cv({"perfect": lambda y, r: y, "bad": lambda y, r: y * 2})
    sel2, _ = select.select_all(cv2, _segs())
    assert sel2.iloc[0]["method"] == "single" and sel2.iloc[0]["models"] == "perfect"


def test_intermittent_rule_uses_rank_not_only_wape():
    # "zeroish" có WAPE thấp nhưng RMSE tệ; rule intermittent dùng trung bình hạng nên không bắt buộc chọn nó
    cv = _cv({"steady": lambda y, r: y * 0.9, "zeroish": lambda y, r: y * 0.0 + (y if r.random() < 0.5 else 0)},
             seg_ids=("a", "b"))
    sel, _ = select.select_all(cv, _segs("intermittent"))
    assert sel.iloc[0]["segment"] == "intermittent"
    assert sel.iloc[0]["best_single_model"] in ("steady", "zeroish")


def test_partial_coverage_model_not_compared():
    cv = _cv({"full": lambda y, r: y * 1.5, "partial": lambda y, r: y * 1.0})
    cv = cv[~((cv["model"] == "partial") & (cv["unique_id"] == "b"))]
    sel, _ = select.select_all(cv, _segs())
    assert "partial" not in sel.iloc[0]["models"]


def test_segment_without_cv_gets_documented_fallback():
    cv = _cv({"good": lambda y, r: y})
    segs = pd.concat([_segs(), pd.DataFrame({"unique_id": ["c"], "segment": ["short"], "is_core": [False]})])
    sel, _ = select.select_all(cv, segs)
    r = sel[sel["segment"] == "short"].iloc[0]
    assert r["models"] == "WindowAverage_13" and np.isnan(r["cv_wape"])


def test_inverse_wape_weights_sum_to_one():
    w = ensemble.inverse_wape_weights([0.5, 1.0])
    assert abs(sum(w) - 1) < 1e-4 and w[0] > w[1]
