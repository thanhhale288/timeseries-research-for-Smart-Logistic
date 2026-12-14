# Model card (bản thô, round 1 cấp item)

Số liệu cập nhật sau sửa lỗi QA (2026-12-14). Nguồn số liệu: `reports/tables/leaderboard_round1.csv`, `model_selection.csv`, `holdout_result.csv`; run `experiments/runs/20261214_round1_item/`.
Tái lập: `python -m src.evaluation.run_round --config experiments/configs/round1_item.yaml` (~12 phút CPU, gồm CES ~4 phút; sau sửa lỗi chỉ chạy lại Track D, N_JOBS=4), rồi `python -m src.selection.select --config ...`, rồi `python -m src.selection.holdout --config ...` (holdout lẽ ra chỉ chạy một lần; đã chạy lần 2 sau sửa lỗi, xem mục Holdout).

## Thiết kế đánh giá
- Biến mục tiêu tạm: y = quantity KHGH các tuần <= HISTORY_END (2026-11-30). Đây KHÔNG phải sản lượng xuất thực.
- Holdout giữ riêng: 13 tuần cuối (2026-09-07 -> 2026-11-30). Backtest chỉ dùng ds <= 2026-08-31; chọn mô hình không đụng holdout.
- Backtest mở rộng: 10 cutoff, bước 4 tuần, h=13: 2025-09-22 -> 2026-06-01. 4 cutoff phủ tuần Tết 2026 (2025-11-17, 2025-12-15, 2026-01-12, 2026-02-09). Tết 2025 KHÔNG được phủ (cần ~23 cutoff). Holdout (Sep-Nov 2026) không có Tết.
- Segment (Syntetos-Boylan) và is_core tính trên TOÀN lịch sử, kể cả cv/holdout: rò rỉ nhẹ trong phân nhóm.
- Mô hình chỉ so trong segment khi phủ đủ chuỗi của segment (tránh so CES chạy trên core với mô hình chạy mọi chuỗi).

## Phương án chọn theo segment (cv, WAPE tất cả horizon; chạy lại sau sửa lỗi static)
| segment | phương án | cv WAPE | đơn tốt nhất |
|---|---|---|---|
| smooth | weighted: lgbm_global, auto_ets | 0.2705 | lgbm_global 0.2828 |
| erratic | weighted: lgbm_global, auto_arima | 0.5010 | lgbm_global 0.5052 (chỉ 19 chuỗi, thắng sát nút) |
| intermittent | single: WindowAverage_4 (baseline) | 1.2142 | WindowAverage_4 |
| lumpy | single: lgbm_global | 1.1636 | lgbm_global (adida 1.272, thắng > 8%) |
| short | WindowAverage_13 (mặc định theo plan, KHÔNG đo được: chuỗi mới chưa có lịch sử tại cutoff) | NaN | - |

Quy tắc: smooth/erratic = WAPE thấp nhất; intermittent/lumpy = trung bình hạng WAPE/RMSE/MASE (WAPE ưu ái dự báo 0: Zero đạt WAPE=1.0 đứng đầu WAPE nhưng bị loại vì vô dụng); ensemble (top-2/3, mean hoặc nghịch đảo WAPE) chỉ giữ nếu WAPE thấp hơn đơn tốt nhất (+RMSE không tệ hơn ở intermittent/lumpy). Zero, KhghAsForecast, ablation không được chọn.

Quy tắc ngưỡng cho nhóm gián đoạn (thêm sau QA M3, cấu hình `selection.min_gain` trong `experiments/configs/round1_item.yaml`, mặc định 2% tương đối cho intermittent và lumpy):
- Theo plan G5, "mô hình ghép chỉ giữ khi thắng mô hình tốt nhất đơn lẻ": ở intermittent/lumpy ensemble phải thắng đơn đã chọn >= 2% WAPE tương đối (và RMSE không tệ hơn); nếu không dùng mô hình đơn.
- Mô hình đơn khác baseline chỉ được chọn nếu thắng baseline tốt nhất (Naive, SeasonalNaive, WindowAverage_4/13) >= 2% WAPE; nếu không chọn baseline (đơn giản nhất ngang hàng).
- Lý do: ở round 1 cũ ensemble của hai segment này thắng đơn chỉ 0,4-1,3%, nhiễu so với sai số lấy mẫu; holdout cho thấy bản ghép thua WindowAverage_4. KHÔNG chọn lại dựa trên holdout (rò rỉ): quy tắc được định nghĩa trên cv. Kết quả sau chạy lại: intermittent -> WindowAverage_4 (adida chỉ kém 0,6%, không thắng ngưỡng); lumpy giữ lgbm_global (thắng adida > 8%, nhờ feature tĩnh đã sửa).
- Hạn chế: cổng 2% chưa phải kiểm định thống kê; lgbm_global ở lumpy dựa phần lớn vào feature tĩnh (xem ablation) mà abc_class / main_customer_id tính trên toàn lịch sử (rò rỉ nhẹ vào cv).

## Leaderboard chính (WAPE, cv, mô hình phủ đủ chuỗi; sau sửa lỗi static)
| nhóm | mô hình | 1-4 | 5-9 | 10-13 | tất cả |
|---|---|---|---|---|---|
| core (99) | auto_ets | 0.516 | 0.581 | 0.628 | 0.574 |
| core | auto_arima | 0.520 | 0.583 | 0.624 | 0.575 |
| core | WindowAverage_4 (mốc) | 0.530 | 0.591 | 0.634 | 0.584 |
| core | lgbm_global | (xem csv) | | | 0.612 |
| smooth (107) | lgbm_global | 0.269 | 0.279 | 0.302 | 0.283 |
| smooth | auto_ets | 0.255 | 0.289 | 0.310 | 0.285 |
| erratic (19) | lgbm_global | 0.496 | 0.500 | 0.520 | 0.505 |
| erratic | auto_arima | 0.500 | 0.512 | 0.526 | 0.513 |
| intermittent (1355) | WindowAverage_4 | 1.088 | 1.231 | 1.337 | 1.214 |
| intermittent | adida | 1.101 | 1.235 | 1.341 | 1.221 |
| lumpy (383) | lgbm_global | 1.093 | 1.186 | 1.209 | 1.164 |
| lumpy | adida | 1.189 | 1.297 | 1.327 | 1.272 |

Đầy đủ (mọi mô hình x segment x bucket, kèm bias, MASE, RMSE) trong leaderboard_round1.csv.

## Holdout (13 tuần cuối) — đã dùng 2 lần
**Holdout đã được dùng LẦN THỨ HAI** (chạy lại với `--force`). Lý do: lần 1 diễn ra trước khi sửa hai lỗi nghiêm trọng của QA (feature tĩnh LightGBM luôn = -1; Tết chưa được mô hình hoá cho các mô hình thống kê/gián đoạn) và trước khi thêm quy tắc ngưỡng ở intermittent/lumpy. Phương án sản xuất đổi nên cần số đo mới. Hệ quả: holdout mất một phần tính "chưa từng thấy": người chọn đã thấy kết quả lần 1 (intermittent/lumpy thua WindowAverage_4) trước khi thêm quy tắc ngưỡng. Quy tắc ngưỡng được định nghĩa trên cv và không tinh chỉnh theo holdout, nhưng đừng coi số holdout lần 2 là ước lượng sạch. Muốn có ước lượng sạch phải dùng giai đoạn mới (từ 2026-12 trở đi). Số lần 1 giữ ở `reports/tables/holdout_result_run1_before_fix.csv`.

WAPE tất cả horizon, selected vs WindowAverage_4 (selected trước sửa -> sau sửa): toàn bộ 0.646 -> 0.630 vs 0.653; core 0.520 -> 0.503 vs 0.539; smooth 0.290 -> 0.298 vs 0.355; erratic 0.804 -> 0.795 vs 0.802; intermittent 1.277 -> 1.179 vs 1.179 (selected chính là WindowAverage_4 nên hoà); lumpy 1.113 -> 1.169 vs 1.035 (lgbm_global THUA WindowAverage_4 trên holdout 13%). Bias selected toàn bộ -0.191 -> -0.228 (dự báo thấp hơn thực tế; cv là +0.03: nhu cầu tăng ở 09-11/2026 làm mọi mô hình lệch thấp). Holdout không có Tết nên điều chỉnh Tết không ảnh hưởng số này.
**Lumpy vẫn thua baseline trên holdout; KHÔNG đổi theo holdout** (rò rỉ), xem TODO bên dưới.

### Cảnh báo độ tin cậy nhóm intermittent và lumpy (1.844 mã, ~37% sản lượng dự báo)
WAPE cấp mã > 1 (cv intermittent 1.21, lumpy 1.16; holdout 1.18 và 1.17) nghĩa là sai số lớn hơn tổng nhu cầu: P50 cấp mã của hai nhóm này KHÔNG dùng cho quyết định từng mã riêng lẻ. Chỉ dùng ở cấp gộp (nhóm hàng / TOTAL) hoặc qua quantile. Hơn 80% tuần có y = 0 nên P10 không hiệu chỉnh được (xem calibration_coverage.csv).
TODO(open): dự báo ở cấp nhóm hàng (plan G2, rủi ro "đa số mã thưa") rồi chia xuống mã theo tỷ trọng; cờ "độ tin thấp" trên dashboard cho các mã này; bù bias theo segment bằng giai đoạn đo mới.

## Ablation Track D (lgbm_global, WAPE cv tất cả horizon; chạy lại sau sửa static)
Lỗi cũ: `load_static` đọc sai cột nên static luôn = -1, ablation "bỏ static" giống hệt (chẩn đoán cũ "nghi mlforecast/LightGBM không dùng cột tĩnh" là SAI). Đã sửa (`src/features/ml_features.py`) + test hồi quy `tests/test_static_fix.py`.
| WAPE cv | lgbm_global | bỏ Tết | bỏ static |
|---|---|---|---|
| tất cả (1864) | 0.759 | 0.814 | 0.741 |
| core (99) | 0.612 | 0.641 | 0.618 |
| smooth | 0.283 | 0.314 | 0.287 |
| erratic | 0.505 | 0.543 | 0.505 |
| intermittent | 1.455 | 1.556 | 1.364 |
| lumpy | 1.164 | 1.183 | 1.296 |
- Tết có ích ở mọi segment (nhất là smooth/erratic, +0.03-0.04 WAPE khi bỏ).
- Static: giúp lumpy (1.296 -> 1.164) và nhẹ ở smooth/core; HẠI intermittent (1.364 -> 1.455) và tổng thể (0.741 -> 0.759). Chưa chọn static theo segment: TODO(open). Rò rỉ nhẹ: abc_class, main_customer_id, avg_unit_price tính trên toàn lịch sử.
- Chỉ Track D (3 mô hình) được chạy lại sau sửa; Track A/B/baseline giữ nguyên (không bị ảnh hưởng bởi lỗi static). Bản cv cũ: `experiments/runs/20261214_round1_item/cv_before_fix.parquet`.

## Điều chỉnh Tết (`src/models/tet_adjust.py`)
Wrapper `TetAdjusted(base)` nhân dự báo tuần trước Tết, tuần chứa Tết, tuần sau Tết (`offsets` -1/0/+1) với hệ số = trung vị theo năm Tết trong train của (y tuần đó / trung bình các tuần lân cận không-Tết), tính theo segment; không có năm Tết trong train thì hệ số = 1. KHÔNG áp cho LightGBM (đã có feature Tết). Đánh giá hậu kỳ trên cv (`python -m src.selection.tet_eval`, hệ số tính chỉ từ ds <= cutoff của từng cutoff), kết quả ở `reports/tables/tet_adjust_eval.csv`, hệ số ở `tet_adjust_factors.csv`:
| cửa sổ | WAPE không điều chỉnh | có điều chỉnh |
|---|---|---|
| 4 cutoff phủ Tết 2026, mọi tuần | 0.692 | 0.666 (-3.8%) |
| chỉ các tuần quanh Tết (mọi cutoff) | 1.052 | 0.849 (-19.3%) |
| tất cả 10 cutoff | 0.670 | 0.659 (-1.6%) |
Giảm ở smooth, erratic, intermittent; lumpy không đổi (phương án chọn là lgbm_global, không áp). Bật trong pipeline cho smooth/erratic/intermittent (`tet_adjust` trong pipeline_weekly.yaml). Giới hạn: hệ số phụ thuộc thứ của mùng 1 (Tết 2024 thứ 7: tuần chứa Tết 0,53; Tết 2025 thứ 4 và 2026 thứ 3: 0); trung vị 3 năm cho tuần chứa Tết ~0 và tuần sau Tết ~1, nên với Tết 2027 (thứ 7, giống 2024) tuần 2027-02-01 bị ép gần 0 (có thể thấp quá so với 0,53 của 2024) còn tuần 2027-02-08 gần như không giảm (2024 gần 0). Mới sửa một phần. TODO(open): hệ số nhận biết thứ trong tuần / lịch nghỉ Tết thật của khách lớn (Honda); chỉ có 3 năm dữ liệu, backtest chỉ phủ Tết 2026.

## Cổng G4
Mốc chính của plan (KHGH-as-forecast) CHƯA đo được (thiếu lịch sử phiên bản KHGH), nên chỉ so với baseline thống kê WindowAverage_4. Ở core, tầm 5-9: auto_ets 0.581 / auto_arima 0.583 vs 0.591 (thắng 1.7%); tầm 10-13: auto_arima 0.624 vs 0.634 (1.6%); tầm 1-4: auto_ets 0.516 vs 0.530. LightGBM toàn cục THUA baseline ở core (0.618 vs 0.584), thắng ở smooth/erratic. Biên thắng nhỏ, chưa kiểm định thống kê; không kết luận được G4 đạt/không cho tới khi có mốc KHGH.

## Giới hạn / mục để lại (TODO(open))
- y = KHGH, không phải xuất thực (thiếu FactInventoryIssue).
- KhghAsForecast chưa chạy được: cần lịch sử phiên bản KHGH; known_plan của LightGBM cũng vậy. Không dùng KHGH tuần sau cutoff làm feature (rò rỉ).
- Track C (foundation) và E (AutoGluon): bỏ qua, cần GPU/thư viện.
- is_core = 99 mã (80% sản lượng), plan nói ~300: chưa thống nhất định nghĩa.
- 'short' chưa đo được trên cv; dùng WindowAverage_13 mặc định.
- Chưa phủ Tết 2025 trong backtest.
- Lỗi đã sửa ngoài phạm vi: src/models/stats_models.py dùng reset_index sai với statsforecast 2.x (yhat = số thứ tự dòng); đã sửa + test hồi quy. Mọi số liệu thống kê cũ (nếu có) cần chạy lại.
- Ablation static: đã sửa (xem trên); còn lại: chưa quyết định dùng static theo segment.
- Điều chỉnh Tết chỉ đúng một phần cho Tết 2027 (xem mục Tết).
- Lumpy: lgbm_global thua WindowAverage_4 trên holdout (1.169 vs 1.035) nhưng được giữ vì quy tắc cv; xem lại bằng giai đoạn mới. Dự báo cấp nhóm rồi chia xuống cho intermittent/lumpy (plan G2) là TODO(open).
- Hiệu chỉnh quantile: `calibration_coverage.csv` nay đo ở các cutoff cách cutoff hiệu chỉnh cuối >= 13 tuần (không chồng lắp); bản chồng lắp cũ ở `calibration_coverage_overlap.csv`.
- P50 các cấp: item = group = TOTAL (cộng dồn khớp); quantile cấp tổng không cộng dồn (xem docs/powerbi_integration.md).
- Tồn an toàn (QA M5): xem docs/operations.md.

