"""Track B: chuỗi gián đoạn (statsforecast). Chỉ nên chạy cho nhóm intermittent/lumpy.

Chọn: CrostonOptimized (tự tối ưu alpha), TSB (alpha_d=0.2 cập nhật xác suất cầu, alpha_p=0.2
cập nhật kích thước; TSB xử lý được chuỗi "lỗi thời" tốt hơn Croston), ADIDA (gộp thời gian
rồi tách), IMAPA (ADIDA nhiều mức gộp). Tất cả cho dự báo phẳng theo horizon (không mùa vụ).
Mỗi lần forecast() fit lại từ đầu. Fallback chuỗi ngắn: trung bình 13 tuần cuối.
"""
from __future__ import annotations

from src.models.stats_models import StatsForecaster


def croston_optimized(**kw) -> StatsForecaster:
    from statsforecast.models import CrostonOptimized
    return StatsForecaster("croston_opt", lambda: CrostonOptimized(), min_len=4, **kw)


def tsb(alpha_d: float = 0.2, alpha_p: float = 0.2, **kw) -> StatsForecaster:
    from statsforecast.models import TSB
    return StatsForecaster("tsb", lambda: TSB(alpha_d=alpha_d, alpha_p=alpha_p), min_len=4, **kw)


def adida(**kw) -> StatsForecaster:
    from statsforecast.models import ADIDA
    return StatsForecaster("adida", lambda: ADIDA(), min_len=4, **kw)


def imapa(**kw) -> StatsForecaster:
    from statsforecast.models import IMAPA
    return StatsForecaster("imapa", lambda: IMAPA(), min_len=4, **kw)


INTERMITTENT_FACTORIES = {
    "croston_opt": croston_optimized,
    "tsb": tsb,
    "adida": adida,
    "imapa": imapa,
}
