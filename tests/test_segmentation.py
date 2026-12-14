import numpy as np
import pandas as pd

from src.features.segmentation import abc_class, adi_cv2, classify, mark_core, segment_series


def test_adi_cv2():
    adi, cv2 = adi_cv2(np.array([0, 10, 0, 10, 0, 0, 10, 0.0]))
    assert adi == 8 / 3 and cv2 == 0


def test_classify_thresholds():
    assert classify(10, 1.0, 0.1) == "short"
    assert classify(52, 1.0, 0.1) == "smooth"
    assert classify(52, 1.0, 1.0) == "erratic"
    assert classify(52, 2.0, 0.1) == "intermittent"
    assert classify(52, 2.0, 1.0) == "lumpy"
    assert classify(52, 1.32, 0.1) == "intermittent"   # ADI >= 1.32 là không đều


def test_segment_series_fake():
    ds = pd.date_range("2025-01-06", periods=52, freq="W-MON")
    rng = np.random.default_rng(0)
    smooth = 100 + rng.normal(0, 5, 52)
    lumpy = np.zeros(52)
    lumpy[[3, 20, 40]] = [1, 500, 20]
    short = np.ones(5)
    panel = pd.concat([pd.DataFrame({"unique_id": u, "ds": ds[:len(y)], "y": y}) for u, y in
                       [("s", smooth), ("l", lumpy), ("t", short)]])
    seg = segment_series(panel).set_index("unique_id")
    assert seg.loc["s", "segment"] == "smooth"
    assert seg.loc["l", "segment"] == "lumpy"
    assert seg.loc["t", "segment"] == "short"


def test_abc_and_core():
    c = abc_class(pd.Series([50.0, 30, 15, 4, 1], index=list("abcde")))
    assert c.tolist() == ["A", "A", "B", "C", "C"]
    assert mark_core(pd.Series([50.0, 30, 15, 4, 1])).tolist() == [True, True, False, False, False]
