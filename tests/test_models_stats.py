import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent))
from test_models_fixtures import check_forecast, make_panel

from src.models.intermittent import INTERMITTENT_FACTORIES
from src.models.stats_models import STATS_FACTORIES

H = 13


@pytest.fixture(scope="module")
def panel():
    return make_panel(n_series=6, n_weeks=120)


@pytest.mark.parametrize("name", list(STATS_FACTORIES))
def test_stats(name, panel):
    m = STATS_FACTORIES[name](n_jobs=1)
    check_forecast(panel, m.forecast(panel, H), H)


@pytest.mark.parametrize("name", list(INTERMITTENT_FACTORIES))
def test_intermittent(name, panel):
    m = INTERMITTENT_FACTORIES[name](n_jobs=1)
    check_forecast(panel, m.forecast(panel, H), H)


def test_short_series_fallback():
    p = make_panel(n_series=3, n_weeks=100)
    short = make_panel(n_series=1, n_weeks=5, seed=3).assign(unique_id="short")
    both = pd.concat([p, short], ignore_index=True)
    m = STATS_FACTORIES["mstl"](n_jobs=1)  # 100 < 104 và 5 tuần: toàn bộ chạy fallback
    check_forecast(both, m.forecast(both, H), H)


def test_gap_filled():
    p = make_panel(n_series=2, n_weeks=60)
    p = p.drop(p.index[10:13])
    m = STATS_FACTORIES["auto_ets"](n_jobs=1)
    check_forecast(p, m.forecast(p, H), H)
