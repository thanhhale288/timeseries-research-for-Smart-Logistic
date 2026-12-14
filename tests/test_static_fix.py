"""Hồi quy MAJOR 2 (QA): static_item.parquet có cột 'unique_id' (RangeIndex); trước đây join hỏng => static luôn -1."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from test_models_fixtures import make_panel

from src.features import ml_features as F
from src.models.ml_global import GlobalLGBMForecaster


def _static_file(tmp_path, ids):
    st = pd.DataFrame({"unique_id": ids, "group_id": pd.array(range(len(ids)), dtype="Int64"),
                       "parent_group_id": pd.array([1, 2] * (len(ids) // 2), dtype="Int64"),
                       "main_customer_id": pd.array(range(100, 100 + len(ids)), dtype="Int64"),
                       "abc_class": list("ABCABCABCA")[: len(ids)]})
    p = tmp_path / "static_item.parquet"
    st.to_parquet(p)
    return p


def test_load_static_reads_unique_id_column(tmp_path):
    ids = [f"{i}" for i in range(10)]
    s = F.load_static(_static_file(tmp_path, ids))
    assert list(s.index) == ids
    df = pd.DataFrame({"unique_id": [f"{i}|9" if i % 2 else f"{i}" for i in range(10)]})
    out, cols = F.attach_static(df, s)
    assert set(cols) == {"group_id", "parent_group_id", "main_customer_id", "abc_class"}
    for c in cols:
        assert out[c].nunique() > 1, c
        assert (out[c] != -1).all(), c


def test_static_on_off_forecasts_differ(tmp_path):
    panel = make_panel(n_series=10, n_weeks=110)
    p = _static_file(tmp_path, list(panel["unique_id"].unique()))
    on = GlobalLGBMForecaster(n_estimators=40, static_path=str(p)).forecast(panel, 13)
    off = GlobalLGBMForecaster(n_estimators=40, use_static=False).forecast(panel, 13)
    assert (on.sort_values(["unique_id", "ds"])["yhat"].to_numpy()
            != off.sort_values(["unique_id", "ds"])["yhat"].to_numpy()).any()
