# Vận hành (G8)

## Lịch chạy (chỉ ghi tài liệu, chưa cài cron)

- Hằng tuần, sáng thứ 2 (sau khi BravoDW export mới): chạy pipeline rồi giám sát.
  ```
  cd <repo> && .venv/bin/python -m src.pipeline.run_weekly --config experiments/configs/pipeline_weekly.yaml
  .venv/bin/python -m src.monitoring.monitor --runs-dir experiments/runs
  ```
  Ví dụ cron (chưa cài): `0 7 * * 1 cd /duong/dan/repo && .venv/bin/python -m src.pipeline.run_weekly --config experiments/configs/pipeline_weekly.yaml >> logs/weekly.log 2>&1`.
  Trên macOS có thể dùng launchd với `StartCalendarInterval` Weekday=1, Hour=7.
- Hằng tháng: chạy lại backtest và chọn lại mô hình (round 1: backtest các track -> `reports/tables/model_selection.csv`
  và `experiments/runs/round1_latest/cv_selected.parquet`), rồi chạy `python -m src.probabilistic.conformal` để cập nhật
  `reports/tables/calibration_coverage.csv`. Pipeline tuần chỉ ĐỌC model_selection.csv, không tự chọn lại.

## Đầu vào / đầu ra

- Đầu vào: 3 CSV BravoDW ở `../data` (hoặc env `SL_RAW_DATA_DIR`). Schema sai thì dừng trước khi dự báo (SchemaError / PipelineError).
- Đầu ra mỗi lần chạy: `experiments/runs/<YYYYMMDD>_weekly/`
  `fact_forecast.parquet|csv`, `forecast_point.parquet` (yhat điểm, dùng cho giám sát), `forecast_aggregate.parquet`
  (group/TOTAL: p50 = tổng p50 cấp mã, quantile hiệu chỉnh riêng, cột p50_own), `comparison_vs_khgh.csv`, `safety_stock.csv`, `manifest.json`.
- `data/` và `experiments/runs/` không push lên git.

## Lưu phiên bản và tái lập

`manifest.json` ghi: run_date, git commit, model_version (commit + hash model_selection), toàn bộ config, số chuỗi,
phương án mô hình theo segment, nguồn hiệu chỉnh, phiên bản thư viện, ghi chú/cảnh báo. Tái lập: checkout đúng commit,
cùng config, cùng bản CSV đầu vào (lưu bản export gốc theo ngày, ngoài repo).
TODO(open): lưu bản sao/hash của CSV đầu vào mỗi tuần (hiện chỉ ghi hash model_selection).

## Giám sát

- `compare_actuals`: WAPE và Bias% của tuần vừa qua theo segment, đối chiếu lần chạy trước với panel mới.
- Cảnh báo khi WAPE > 1.3 x WAPE backtest (đọc từ model_selection.csv, thiếu thì từ leaderboard) hoặc FactForecast sai schema.
- Cần >= 30 dòng thực tế mỗi segment mới cảnh báo WAPE.
- Hạn chế: "thực tế" hiện là KHGH snapshot, chưa phải thực xuất (TODO(open) FactInventoryIssue).

## Cảnh báo tồn an toàn (QA M5; công thức KHÔNG đổi)

Không dùng `safety_stock.csv` cho quyết định mua hàng cho tới khi có lead time thật và mô phỏng thiếu hàng. Số đo QA (trước sửa): tổng tồn an toàn 9,45 triệu so với P50 trong lead time 11,22 triệu (84%); lumpy 1,91 triệu so với 0,83 triệu (2,29 lần); 1.041/2.115 mã có tồn an toàn > 3 lần P50. Đo lại sau sửa lỗi (lần chạy 2026-12-14): tổng 10,09 triệu so với 10,96 triệu (92%); lumpy 2,31 triệu so với 0,40 triệu (5,8 lần); intermittent 3,23 so với 3,16 triệu; 1.587/2.115 mã có tồn an toàn > 3 lần tổng P50 tuần (tiêu chí xấp xỉ; lumpy xấu hơn vì phương án lumpy nay là lgbm_global có P50 thấp hơn).
Nguyên nhân: (1) P90 của nhóm gián đoạn quá rộng (hơn 80% tuần y = 0, phần dư conformal tỉ lệ theo trung bình 52 tuần trong khi yhat mã nhỏ gần 0); (2) lead time chỉ là placeholder 4 tuần, mức phục vụ ABC chờ nghiệp vụ chốt.
TODO(open) (chưa làm, cần quyết định nghiệp vụ): chặn trên tồn an toàn theo số tuần nhu cầu (ví dụ <= k tuần x trung bình); tính tồn an toàn ở cấp nhóm hàng rồi chia xuống; mô phỏng thiếu hàng trên 2025-2026 (cần FactInventoryIssue, FactOpenInventory, lịch sử phiên bản KHGH).

## Điều chỉnh Tết và hiệu chỉnh quantile

- `tet_adjust` trong `pipeline_weekly.yaml` (enabled, segments, offsets) bật nhân hệ số Tết cho dự báo thống kê/gián đoạn; không áp cho LightGBM. Cập nhật danh sách segment từ `reports/tables/tet_adjust_eval.csv` (cột enable) sau mỗi lần backtest.
- `python -m src.selection.tet_eval --config experiments/configs/round1_item.yaml` đánh giá hậu kỳ trên cv.
- `python -m src.probabilistic.conformal` ghi `calibration_coverage.csv` (cutoff đo cách cutoff hiệu chỉnh cuối >= 13 tuần) và `calibration_coverage_overlap.csv` (giao thức cũ).
- Số luồng: `config.N_JOBS` = 4 (đổi bằng env `SL_N_JOBS`); test đặt 1 (LightGBM nhiều luồng sau numba trong cùng tiến trình từng làm segfault).

## Mục để lại (TODO(open))

- Ghi FactForecast vào BravoDW: cần schema đích, quyền ghi.
- Lead time và mức phục vụ: placeholder trong YAML, chờ nghiệp vụ chốt.
- Mô phỏng thiếu hàng/tồn kho: cần FactInventoryIssue, FactOpenInventory, lịch sử phiên bản KHGH.
- Mở rộng dự báo NVL qua BOM (nhu cầu thành phẩm x định mức) và gợi ý đơn mua theo nhà cung cấp: cần bảng BOM và nhà cung cấp.
- Dự báo theo khách (customer_id khác -1): chưa làm.
