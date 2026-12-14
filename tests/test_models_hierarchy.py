import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent))
from test_models_fixtures import make_panel

from src.models.hierarchy import reconcile
from src.models.stats_models import StatsForecaster, auto_ets


def _setup():
    p = make_panel(n_series=6, n_weeks=80)
    ids = sorted(p["unique_id"].unique())
    hier = pd.DataFrame({"unique_id": ids, "group_id": ["g1", "g1", "g2", "g2", "g2", "g3"]})
    base = auto_ets(n_jobs=1).forecast(p, 13).rename(columns={"yhat": "ets"})
    return p, hier, base


def test_bottom_up_coherent():
    _, hier, base = _setup()
    out = reconcile(base, hier, "bottom_up")
    m = dict(zip(hier["unique_id"], hier["group_id"]))
    items = out[out["unique_id"].isin(m)]
    total = out[out["unique_id"] == "TOTAL"].set_index("ds")["ets"]
    groups = out[out["unique_id"].str.startswith("G:")]
    gsum = groups.groupby("ds")["ets"].sum()
    isum = items.groupby("ds")["ets"].sum()
    np.testing.assert_allclose(total.sort_index(), isum.sort_index(), rtol=1e-6)
    np.testing.assert_allclose(gsum.sort_index(), isum.sort_index(), rtol=1e-6)
    # từng group = tổng item của nó
    items = items.assign(g="G:" + items["unique_id"].map(m)).groupby(["g", "ds"])["ets"].sum()
    for (g, ds), v in items.items():
        assert groups[(groups.unique_id == g) & (groups.ds == ds)]["ets"].iloc[0] == pytest.approx(v)
    # đáy giữ nguyên dự báo gốc
    merged = base.merge(out, on=["unique_id", "ds"], suffixes=("_b", "_r"))
    np.testing.assert_allclose(merged["ets_b"], merged["ets_r"], rtol=1e-6)


def test_mint_coherent():
    p, hier, base = _setup()
    fit = p.assign(ets=p.groupby("unique_id")["y"].shift(1).bfill())[["unique_id", "ds", "ets"]]
    out = reconcile(base, hier, "mint_shrink", insample=p, fitted=fit)
    m = set(hier["unique_id"])
    isum = out[out["unique_id"].isin(m)].groupby("ds")["ets"].sum()
    total = out[out["unique_id"] == "TOTAL"].set_index("ds")["ets"]
    np.testing.assert_allclose(isum.sort_index(), total.sort_index(), rtol=1e-6)


def test_mint_needs_residuals():
    _, hier, base = _setup()
    with pytest.raises(NotImplementedError):
        reconcile(base, hier, "mint_shrink")
