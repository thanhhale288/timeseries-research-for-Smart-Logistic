# Script tạo số liệu cho report

Chạy từ thư mục gốc repo, kết quả trung gian ghi vào thư mục `OUT` (ví dụ `/tmp/e2e`):

```bash
OUT=/tmp/e2e; mkdir -p $OUT
python3 reports/e2e-plan/scripts/analysis.py $OUT          # eda.json + chuỗi tuần (pandas)
uv run --python 3.12 --with statsforecast --with pandas --with pyarrow python reports/e2e-plan/scripts/backtest.py $OUT   # bt.json
uv run --python 3.12 --with statsforecast --with pandas --with pyarrow python reports/e2e-plan/scripts/interval.py $OUT   # interval.json
```

Số liệu trong `data.js` được lấy từ `eda.json`, `bt.json` và `interval.json`. Build lại report: `python3 ~/.claude/skills/html-report/scripts/build.py reports/e2e-plan`.
Dùng Python 3.12, vì statsforecast 2.1.1 chưa có bản cài sẵn cho Python 3.14 free-threaded.
