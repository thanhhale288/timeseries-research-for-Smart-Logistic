"""Hợp đồng chung của bản build thô (raw build).

Mọi module trong src/ dùng các hằng số và quy ước ở đây. Đổi ở đây, không hard-code chỗ khác.

Quy ước dữ liệu
---------------
Panel (long format, giống Nixtla):
    unique_id : str              id chuỗi, ví dụ "607521" (item_id) hoặc "607521|198801" (item_id|customer_id)
    ds        : datetime64[ns]   ngày thứ 2 đầu tuần (W-MON)
    y         : float >= 0       số lượng trong tuần

Forecaster (mọi mô hình, kể cả baseline):
    class Forecaster(Protocol):
        name: str
        def forecast(self, train: pd.DataFrame, h: int) -> pd.DataFrame: ...
    - train: panel chỉ chứa dữ liệu <= ngày cắt (cutoff). Có thể có cột ngoại sinh thêm.
    - trả về DataFrame [unique_id, ds, yhat] cho h tuần tiếp theo sau ds lớn nhất của từng chuỗi,
      yhat >= 0 (clip về 0). Có thể trả nhiều mô hình bằng cột 'model' (khi đó trả [unique_id, ds, model, yhat]).

Kết quả backtest (cv_df):
    [unique_id, ds, cutoff, horizon, model, y, yhat]   horizon = 1..H
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Protocol

import pandas as pd

# ---- Đường dẫn -------------------------------------------------------------
REPO_ROOT = Path(__file__).resolve().parents[1]
# 3 file CSV export BravoDW nằm NGOÀI repo (../data), không push lên git
RAW_DATA_DIR = Path(os.environ.get("SL_RAW_DATA_DIR", REPO_ROOT.parent / "data"))
PROCESSED_DIR = REPO_ROOT / "data" / "processed"
INTERIM_DIR = REPO_ROOT / "data" / "interim"
EXTERNAL_DIR = REPO_ROOT / "data" / "external"
TABLES_DIR = REPO_ROOT / "reports" / "tables"
FIGURES_DIR = REPO_ROOT / "reports" / "figures"
RUNS_DIR = REPO_ROOT / "experiments" / "runs"
CONFIGS_DIR = REPO_ROOT / "experiments" / "configs"

# ---- Bài toán (plan.md mục 2) ---------------------------------------------
FREQ = "W-MON"
H = 13                      # 13 tuần ~ 90 ngày
SEASON_LENGTH = 52          # mùa vụ năm theo tuần
QUANTILES = [0.10, 0.25, 0.50, 0.75, 0.90]
HORIZON_BUCKETS = {"1-4": (1, 4), "5-9": (5, 9), "10-13": (10, 13)}   # ~ 30/60/90N
SEED = 42
N_JOBS = int(os.environ.get("SL_N_JOBS", 4))   # số tiến trình/luồng tối đa cho statsforecast và LightGBM (máy dùng chung; không dùng -1). Các nơi dùng đọc config.N_JOBS lúc gọi (None = mặc định); test đặt 1

# ---- Mốc thời gian dữ liệu ------------------------------------------------
SNAPSHOT_DATE = pd.Timestamp("2026-12-08")   # thời điểm export BravoDW
# Tuần đầy đủ cuối cùng trước snapshot. Sau mốc này DeliveryPlan là KẾ HOẠCH tương lai, không phải lịch sử.
HISTORY_END = pd.Timestamp("2026-11-30")

# ---- Backtest (plan.md G3, giữ giao thức BT-01) ---------------------------
# Plan yêu cầu >= 8 lần cắt VÀ phủ mùa Tết. Với bước 4 tuần, 8 cutoff bắt đầu 2026-02-16 (trượt Tết 2026 1 tuần);
# 10 cutoff bắt đầu 2026-01-19 nên cửa sổ dự báo phủ tuần Tết 2026-02-16. Tết 2025 cần ~23 cutoff: chưa làm (chi phí).
N_WINDOWS = 10
STEP_SIZE = 4

# ---- Phân nhóm Syntetos–Boylan (plan.md G2) -------------------------------
ADI_THRESHOLD = 1.32
CV2_THRESHOLD = 0.49
MIN_HISTORY_WEEKS = 13      # ít hơn => nhóm "short"
SEGMENTS = ["smooth", "erratic", "intermittent", "lumpy", "short"]

# ---- Lịch Việt Nam --------------------------------------------------------
TET_DATES = [pd.Timestamp(d) for d in ("2024-02-10", "2025-01-29", "2026-02-17", "2027-02-06")]


class Forecaster(Protocol):
    name: str

    def forecast(self, train: pd.DataFrame, h: int) -> pd.DataFrame: ...
