import os

# Test chạy 1 luồng: LightGBM n_jobs>1 sau khi numba/statsforecast đã chạy trong cùng tiến trình có thể segfault (OpenMP).
os.environ.setdefault("SL_N_JOBS", "1")
