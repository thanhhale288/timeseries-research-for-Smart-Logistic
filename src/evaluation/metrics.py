"""Các chỉ số đánh giá (numpy thuần, an toàn khi mẫu số = 0 -> trả NaN)."""
from __future__ import annotations

import numpy as np


def _a(x) -> np.ndarray:
    return np.asarray(x, dtype=float)


def _div(num: float, den: float) -> float:
    return float(num / den) if den > 0 else float("nan")


def wape(y, yhat) -> float:
    """WAPE = sum|y-yhat| / sum|y|."""
    y, yhat = _a(y), _a(yhat)
    return _div(np.abs(y - yhat).sum(), np.abs(y).sum())


def bias_pct(y, yhat) -> float:
    """Bias% = sum(yhat-y) / sum(y). Dương = dự báo cao hơn thực tế."""
    y, yhat = _a(y), _a(yhat)
    return _div((yhat - y).sum(), np.abs(y).sum())


def mae(y, yhat) -> float:
    return float(np.abs(_a(y) - _a(yhat)).mean())


def rmse(y, yhat) -> float:
    return float(np.sqrt(((_a(y) - _a(yhat)) ** 2).mean()))


def _naive_scale(y_train, season: int, squared: bool) -> float:
    y_train = _a(y_train)
    if len(y_train) <= season:
        return float("nan")
    d = y_train[season:] - y_train[:-season]
    return float((d**2).mean() if squared else np.abs(d).mean())


def mase(y, yhat, y_train, season: int = 1) -> float:
    """MAE chia cho MAE của naive mùa vụ trên tập train. Scale = 0 -> NaN."""
    s = _naive_scale(y_train, season, squared=False)
    return float(mae(y, yhat) / s) if s > 0 else float("nan")


def rmsse(y, yhat, y_train, season: int = 1) -> float:
    s = _naive_scale(y_train, season, squared=True)
    return float(np.sqrt(((_a(y) - _a(yhat)) ** 2).mean() / s)) if s > 0 else float("nan")


def pinball_loss(y, q_pred, q: float) -> float:
    """Pinball loss trung bình cho phân vị q."""
    d = _a(y) - _a(q_pred)
    return float(np.maximum(q * d, (q - 1) * d).mean())


def coverage(y, lo, hi) -> float:
    """Tỉ lệ quan sát nằm trong [lo, hi]."""
    y = _a(y)
    return float(((y >= _a(lo)) & (y <= _a(hi))).mean())
