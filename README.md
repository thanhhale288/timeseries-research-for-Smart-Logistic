# timeseries-research-for-Smart-Logistic

Nghiên cứu các phương pháp **dự báo chuỗi thời gian (time series forecasting)** cho dự án Smart Logistic
(ví dụ: dự báo nhu cầu, số lượng đơn hàng, tồn kho, thời gian giao hàng).

## Cấu trúc thư mục

```
.
├── data/                 # KHÔNG push lên git (xem .gitignore)
│   ├── raw/              # dữ liệu gốc, không chỉnh sửa
│   ├── interim/          # dữ liệu đang xử lý dở
│   ├── processed/        # dữ liệu sạch, sẵn sàng cho mô hình
│   └── external/         # dữ liệu bên ngoài (ngày lễ, thời tiết, ...)
├── notebooks/            # thử nghiệm, EDA (đánh số 01_, 02_, ...)
├── src/
│   ├── data/             # đọc, làm sạch, chia train/test
│   ├── features/         # lag, rolling, calendar features
│   ├── models/           # baseline, thống kê, ML, DL
│   ├── evaluation/       # metric (MAE, RMSE, MAPE), backtesting
│   └── utils/            # hàm tiện ích chung
├── experiments/
│   ├── configs/          # file YAML cấu hình từng thí nghiệm
│   └── runs/             # kết quả chạy (không push)
├── models/               # model đã train (không push)
├── reports/
│   ├── figures/          # biểu đồ
│   └── tables/           # bảng so sánh kết quả
├── plan/
│   └── plan.md           # kế hoạch end-to-end dự báo (G1 → G8)
├── docs/
│   ├── literature/       # tóm tắt paper
│   └── meeting-notes/    # biên bản họp
└── tests/
```

## Bắt đầu

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Quy ước

- Dữ liệu và model nặng không đưa lên git. Ghi nguồn tải dữ liệu vào `data/README` hoặc `docs/`.
- Mỗi thí nghiệm có một file cấu hình trong `experiments/configs/` để chạy lại được.
- Ghi kết quả so sánh vào `reports/tables/`.
