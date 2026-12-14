# Báo cáo QA độc lập: bản build thô dự báo nhu cầu (branch build/raw-ai-build, chưa commit)

Ngày kiểm: 2026-12-14. Người kiểm: subagent QA. Không sửa code/test/config; chỉ chạy lại 4 lệnh pipeline nhẹ (ghi đè output), pytest, và vài script đọc-chỉ trong thư mục scratch.
Môi trường: .venv/bin/python, OMP/OPENBLAS threads = 4. Lưu ý: `StatsForecaster` mặc định `n_jobs=-1` (stats_models.py:72) và pipeline_weekly.yaml để `model_params: {}`, nên run_weekly (~39 s) vẫn dùng mọi core cho statsforecast; biến môi trường không giới hạn được. Không còn tiến trình con mồ côi sau khi chạy (đã kiểm `ps`; không có tiến trình train nào đang chạy khi bắt đầu).

## 1. Tóm tắt 5 dòng
1. 76/76 test qua; 4 lệnh pipeline chạy sạch, tái lập được (run_baseline 2 lần cho cv.parquet và leaderboard trùng hash SHA-256). Không có BLOCKER (không lỗi làm hỏng pipeline hay rò rỉ y tương lai vào train/backtest).
2. Tổng P50 13 tuần sau sửa yhat: 30/60/90N = 11,09 / 24,21 / 35,25 triệu (lần trước 11,48 / 24,83 / 36,12 triệu: thấp hơn 3,4% / 2,5% / 2,4%). Hợp lý so với lịch sử (4 tuần gần nhất 11,50 triệu; 13 tuần gần nhất 37,66 triệu; cùng kỳ năm trước 32,95 triệu; tháng 8,9–14,6 triệu).
3. MAJOR chính: (a) dự báo Tết 2027 chỉ giảm ở tuần 2027-02-01 (-19%), tuần 2027-02-08 vẫn 2,69 triệu dù Tết 2024 (cũng rơi thứ 7) cho thấy tuần sau Tết gần bằng 0; (b) ablation "bỏ static" giống hệt vì `load_static` hỏng, static luôn = -1 (mọi giá trị trùng nhau); (c) phương án chọn cho intermittent/lumpy thua WindowAverage_4 trên holdout và WAPE > 1; bias holdout -19%; (d) P50 các cấp không cộng dồn (item 35,25 / group 32,39 / TOTAL 37,00 triệu); (e) tồn an toàn bằng 84% nhu cầu trong lead time (lumpy 2,3 lần), 1.041/2.115 mã có SS > 3 lần P50; (f) calibration_coverage.csv cũ (sinh trước khi round 1 chạy lại).
4. Phần thiếu dữ liệu đều được đánh dấu TODO(open) rõ ràng (KHGH theo phiên bản, thực xuất, lead time, ghi BravoDW, Track C/E, MinT, mô phỏng thiếu hàng, dự báo theo khách); không thấy hạng mục MISSING không đánh dấu, trừ vài điểm nhỏ ở mục 5.
5. Bảo mật ổn: cột contact bị bỏ ngay khi đọc (load.py:27), CSV gốc nằm ngoài repo, data/ và experiments/runs/ được .gitignore; các bảng reports/tables/*.csv sẽ bị track nhưng chỉ chứa mã hàng và số lượng, không có dữ liệu cá nhân.

## 2. Kết quả chạy

| Bước | Lệnh | Kết quả | Thời gian |
|---|---|---|---|
| Test | .venv/bin/pytest -q | 76 passed, 10.182 warnings (DeprecationWarning timedelta numpy trong tests/test_probabilistic.py:20, tests/test_selection.py:14-15) | 19,1 s (wall 21,2 s) |
| 1 | python -m src.data.build_panel | OK. Cảnh báo dữ liệu: 1.419 dòng trùng hoàn toàn, 9.670 trùng theo khoá (chưa khử trùng, đã ghi ở data_dictionary.md:61). panel_item (218.270 dòng), panel_item_customer 386.833, panel_group 1.134, panel_total 153, future_plan_item 803, static_item 2.115 | 2,8 s |
| 2 | python -m src.features.segmentation | OK. intermittent 1.452, lumpy 392, short 140, smooth 112, erratic 19; core = 99 | 0,7 s |
| 3 | python -m src.evaluation.run_baseline --config experiments/configs/baseline_item.yaml | OK, 10 cutoff. WAPE tổng (bucket all) core: WA13 0,646 (đứng đầu), SeasonalNaive 0,757, Zero 1,000 | 7,2 s |
| 4 | python -m src.pipeline.run_weekly --config experiments/configs/pipeline_weekly.yaml | OK. 2.115 chuỗi, 27.495 dòng FactForecast, tuần 2026-12-07 đến 2027-03-01. Notes trong manifest chỉ có cảnh báo lead time placeholder (không mô hình nào lỗi/fallback) | 39,0 s |
| Tái lập | run_baseline chạy lần 2 | cv.parquet 56e18b977b9b, leaderboard.csv 44a4303120e4: giống hệt lần 1 | 7 s |

So sánh tổng P50 (triệu, FactForecast item-level; yhat điểm lần lượt 11,42 / 24,86 / 35,96):

| Tầm | Lần này | Lần trước | Chênh | KHGH đã biết | Thực tế gần nhất (4/9/13 tuần cuối) |
|---|---|---|---|---|---|
| 30N (tuần 1–4) | 11,09 | 11,48 | -3,4% | 8,22 | 11,50 |
| 60N (tuần 1–9) | 24,21 | 24,83 | -2,5% | 9,04 | 26,50 |
| 90N (tuần 1–13) | 35,25 | 36,12 | -2,4% | 9,48 | 37,66 |

Lưu ý: "thực tế" ở đây là KHGH snapshot (y chưa phải thực xuất).

## 3. Phát hiện

### BLOCKER
Không có. Kiểm chứng: train luôn lọc `ds <= cutoff` kèm assert (backtest.py:54-55), cv không chạm holdout (run_round.py:105), panel không có tuần sau HISTORY_END (validate_panel run_weekly.py:171-172; panel max ds = 2026-11-30, future_plan_item min ds = 2026-12-07 chỉ dùng để đối chiếu ở run_weekly.py:323).

### MAJOR

**M1. Tết 2027 gần như không được mô hình hoá; tuần 2027-02-08 không giảm.**
- File: src/features/ml_features.py:40-57 (tet_features), src/models/stats_models.py:98-124 (season_length=1), src/features/calendar.py (không được import ở đâu), src/config.py:69.
- Bằng chứng (forecast_aggregate.parquet, TOTAL, P50): 2027-01-25: 2,86 triệu; 2027-02-01: 2,33 triệu (-19%); 2027-02-08: 2,69 triệu; 2027-02-15: 2,73 triệu. Lịch sử tổng theo tuần: Tết 2024 (thứ 7, 2024-02-10) tuần 02-05 = 1,13 triệu (0,53), tuần 02-12 = 0,056 triệu (0,03); Tết 2025 (thứ 4) và 2026 (thứ 3): tuần chứa Tết = 0. Tết 2027 là thứ 7 (2027-02-06) giống 2024, nên tuần 02-08 rất có thể gần 0 và tuần 02-01 giảm nhiều hơn 19%. Phân rã yhat theo segment: mức giảm ở 02-01 đến từ smooth (1,56 -> 1,04 triệu, chỉ qua phần LightGBM 1/3 trọng số); intermittent phẳng 774.183/tuần suốt (ADIDA/IMAPA/WA4 không biết Tết); lumpy dao động nhẹ.
- Hệ quả: P50 90N có thể cao hơn thực tế khoảng 2,5–3 triệu (tuần 02-08 ~2,7 triệu + phần thiếu ở 02-01).
- Đề xuất: (1) quy tắc cửa sổ nghỉ theo ngày (calendar.py đã có TET_BEFORE/AFTER nhưng chưa dùng) để quyết định tuần nào chứa ngày nghỉ, thay vì `floor(diff/7)==0`; (2) nhân hệ số Tết theo lịch sử (0,53 / 0,03 / 0) lên P50 và quantile cấp tổng rồi chia xuống item; (3) báo nghiệp vụ lịch nghỉ Tết thật của khách lớn (Honda 58% sản lượng).

**M2. Feature tĩnh LightGBM không bao giờ hoạt động; chẩn đoán trong model_card sai.**
- File: src/features/ml_features.py:86-87 (`load_static`), dùng ở src/models/ml_global.py:73-75,80; ablation ở src/models/registry.py:42.
- Nguyên nhân: static_item.parquet có cột `unique_id`, không có `item_id`. Dòng 87 `s.reset_index().rename(columns={"index": "item_id", "unique_id": "item_id"})` tạo hai cột cùng tên `item_id` (cột đầu là số thứ tự dòng), nên `item.map(static[c])` gần như toàn NaN, bị fillna(-1).
- Đo: `attach_static` trên 150 mã cho group_id, parent_group_id, main_customer_id, abc_class đều có nunique = 1; dự báo bật/tắt static chênh tối đa 0,0 (tổng 26.751.071 cả hai). Leaderboard: lgbm_global và lgbm_global_no_static trùng WAPE tới chữ số thứ 5 ở mọi segment. docs/model_card.md ("nghi mlforecast/LightGBM không dùng cột tĩnh") cần sửa.
- Đề xuất: đọc cột `unique_id` làm item_id (hoặc `reset_index(drop=True)` rồi rename), thêm test khẳng định nunique > 1, chạy lại Track D và ablation. Lưu ý khi sửa: abc_class, main_customer_id, avg_unit_price tính trên toàn lịch sử (build_panel.py:67-80), là rò rỉ nhẹ nếu dùng làm feature backtest.

**M3. Phương án chọn cho intermittent/lumpy thua baseline trên holdout; WAPE > 1; bias thấp hệ thống.**
- File: src/selection/select.py:41-46,69 (xếp hạng trung bình WAPE/RMSE/MASE, ensemble chỉ cần thắng 0,4–1,3% trên cv), reports/tables/holdout_result.csv, reports/tables/model_selection.csv.
- Bằng chứng holdout (WAPE, selected vs WindowAverage_4): intermittent 1,277 vs 1,179; lumpy 1,113 vs 1,035; erratic 0,804 vs 0,802; smooth 0,290 vs 0,356; toàn bộ 0,646 vs 0,653. Bias selected: tổng -0,191, erratic -0,732, lumpy -0,307, smooth -0,171 (cv là +0,03 đến +0,05: lệch pha vì nhu cầu tăng ở 09–11/2026). Intermittent+lumpy chiếm 1.844 mã, ~37% sản lượng dự báo (0,28 + 0,089).
- Trọng số "weighted" thực chất là trung bình đều (0,3331/0,3319/0,3350...), ensemble thắng đơn 0,4% (intermittent cv 1,216 vs 1,221), chưa kiểm định ý nghĩa (model_card đã thừa nhận).
- Hệ quả tồn kho: WAPE > 1 nghĩa là sai số item-level lớn hơn tổng nhu cầu, tệ hơn dự báo 0 (Zero = 1,000 nhưng vô dụng). Số điểm P50 theo mã của nhóm này không đủ tin; chỉ dùng được ở cấp gộp (group/TOTAL) hoặc qua quantile. Pipeline vẫn dùng đúng selection này (xem M4 phần d).
- Đề xuất: ghi rõ trong dashboard cờ "độ tin thấp" cho 1.844 mã; cân nhắc đổi sang WindowAverage_4 hoặc dự báo ở cấp nhóm rồi chia xuống cho 2 segment này (holdout đã dùng một lần nên đổi quy tắc phải đo lại bằng giai đoạn mới); bù bias bằng hệ số hiệu chỉnh theo segment.

**M4. P50 các cấp không cộng dồn; FactForecast chỉ có cấp item.**
- File: src/pipeline/run_weekly.py:306-311 (bottom-up cho yhat, quantile hiệu chỉnh riêng từng cấp, dòng 204-230), src/pipeline/fact_forecast.py:29.
- Đo: yhat cộng dồn khớp (|chênh| tối đa 9e-10 ở 104 dòng group-tuần, 3e-9 ở TOTAL), quantile đơn điệu và >= 0 (0 vi phạm / 27.495 dòng, không trùng khoá, horizon 1..13), nhưng P50: tổng item 35,25 triệu, tổng 8 group 32,39 triệu, TOTAL 37,00 triệu (P90: item 55,23, TOTAL 43,63). Dashboard cộng P50 item sẽ ra số khác với dòng TOTAL (5%).
- Ghi chú: FactForecast (plan G7) khớp schema cột/kiểu; group/TOTAL nằm ở forecast_aggregate.parquet với schema khác, chưa vào FactForecast.
- Đề xuất: dùng một thước đo cộng dồn được (yhat hoặc "P50 = yhat đã chỉnh bias") làm số hiển thị tổng, ghi chú rõ quantile không cộng dồn; thêm group/TOTAL vào FactForecast bằng quy ước item_id riêng khi chốt với IT.

**M5. Tồn an toàn đề xuất quá lớn so với nhu cầu (dù lead time là placeholder).**
- File: src/probabilistic/safety_stock.py:109-115, experiments/configs/pipeline_weekly.yaml (lead_time_weeks: 4, placeholder).
- Đo (safety_stock.csv): tổng tồn an toàn 9,45 triệu vs P50 trong lead time 11,22 triệu (84%); lumpy 1,91 triệu vs 0,83 triệu (2,29 lần); intermittent 3,00 vs 3,10 triệu; 1.041/2.115 mã có SS > 3 lần P50. Ví dụ mã 1091161: tổng P50 tuần 0,52, tồn an toàn 143. Nguyên nhân: phần dư tỉ lệ chia scale = trung bình 52 tuần nhưng yhat của mã nhỏ gần 0.
- Lưu ý: p50_lt (cửa sổ conformal, 11,22 triệu) khác tổng P50 tuần (11,09 triệu) vì hai cách tính khác nhau.
- Đề xuất: không dùng bảng này cho quyết định mua hàng cho tới khi có lead time thật và mô phỏng thiếu hàng (simulate_policy đang TODO(open)); cân nhắc trần SS theo số tuần nhu cầu.

**M6. reports/tables/calibration_coverage.csv đã cũ so với cv_selected hiện hành.**
- Mốc thời gian: calibration_coverage.csv 15:25:49 (trước sửa stats_models.py 15:26:00), còn cv_selected.parquet 15:37:10 (sau). Chạy lại conformal ra scratch (không ghi đè): pinball hiệu chỉnh tổng 359,5 (file cũ 399,1), cov_p90 tổng 0,930 (cũ 0,931), cov_p10_p90 0,836 (cũ 0,845). Tức file trong repo chưa phản ánh run hiện tại; cần chạy lại `python -m src.probabilistic.conformal`.
- Về chất lượng (số mới): cov_p90 theo segment 0,925–0,940 (đạt mục tiêu 85–95%), nhưng P10 của intermittent/lumpy không hiệu chỉnh được: cov_p10 = 0,932 (intermittent) và 0,830 (lumpy) so với mục tiêu 0,10, vì hơn 80% tuần có y = 0 (P10 = 0). Khoảng P10–P90 phủ 0,81–0,87 (mục tiêu 0,80).
- Kiểm tra hiệu chỉnh/đo tách theo cutoff (conformal.py:141-143): 5 cutoff đầu hiệu chỉnh, 5 cutoff cuối đo; nhưng cửa sổ dự báo 13 tuần, bước 4 tuần nên cửa sổ đo chồng ~9 tuần lên cửa sổ hiệu chỉnh gần nhất: coverage đo được có phần lạc quan (chưa định lượng). Ngoài ra cv_selected cũng là cv dùng để chọn mô hình, nên chưa độc lập.

### MINOR

1. **Rò rỉ nhẹ ở phân nhóm (segment, is_core, abc_class, main_customer) tính trên toàn lịch sử.** segmentation.py:43-56, build_panel.py:67-80, run_baseline.py:34, holdout.py:44. Đo: tính lại segment chỉ với ds <= 2026-08-31 thì 7,7% chuỗi đổi segment (1.965 chuỗi có dữ liệu), is_core đổi 0,2%; tại cutoff đầu 2025-09-22: 16,1% đổi, is_core 1,1%. Ảnh hưởng tới cv/holdout nhỏ nhưng làm số đẹp hơn thực tế. model_card.md đã nêu "rò rỉ nhẹ". Đề xuất: tính segment theo từng cutoff khi backtest.
2. **Holdout "chạy một lần" chỉ được thực thi bằng việc file tồn tại** (holdout.py:81-82, có --force). Chưa kiểm chứng đây có phải lần chạy duy nhất (holdout_result.csv 15:38:17, ngay sau select 15:37:09). Mô hình sản xuất không bị chỉnh sau khi biết holdout, đúng quy trình, nhưng M3 cho thấy kết quả holdout tệ hơn baseline và chưa có phản hồi.
3. **leaderboard_baseline.csv dùng cv chạm holdout:** baseline_item.yaml không cắt 13 tuần cuối (cutoff cuối 2026-08-31, đích tới 2026-11-30; run_baseline.py:25). Baseline không dùng để chọn mô hình nhưng monitor.baseline_wape (monitor.py:77-83) có thể lấy từ file này. Ngoài ra chỉ 2/10 cutoff phủ Tết 2026 (round 1: 4/10), Tết 2025 không được phủ (config.py:57-58 đã nêu là chưa làm; comment "10 cutoff bắt đầu 2026-01-19" không khớp cutoff thật 2025-12-22 / 2025-09-22).
4. **Không có mốc KHGH-as-forecast** (run_baseline.py:39 bỏ 'khgh'; baselines.py:85-98 raise NotImplementedError). Đã đánh dấu TODO(open). Hệ quả: cổng G4 và "mô hình nào không thắng KHGH thì không có giá trị" chưa đánh giá được.
5. **Duplicate/độ phủ code:**
   - Nhiều bản cài "chuỗi dày + ngày tương lai": stats_models.py:28-66 (densify, future_dates, fallback_mean, finalize), baselines.py:10-28 (_series_arrays, _assemble), build_panel.py:27-39 (weekly_panel). `fallback_mean` (13 tuần cuối) lặp logic WindowAverage_13 (baselines.py:67-73). WindowAverage chỉ cài một nơi.
   - Hai bản BASELINE_SPEC(S): run_weekly.py:40 và registry.py:19; hai bản get_forecaster: run_weekly.py:93, registry.py:68, run_round.py:57 (_make).
   - Hai định nghĩa Tết trái dấu: ml_features.py:40-57 (weeks_to_tet > 0 là Tết sắp tới; tet_window = -2..+3) và calendar.py:41-42 (weeks_to_tet âm là trước Tết; tet_window = |wt| <= 2). calendar.py không được import ở đâu (module chết, chỉ có test).
   - Metric trùng: conformal.pinball / evaluate (conformal.py:113-132) lặp metrics.pinball_loss / coverage; metrics.rmsse, pinball_loss, coverage, registry.candidates_for chỉ được test dùng. conformal.horizon_bucket lặp vòng bucket ở leaderboard.py:60, holdout.py:48.
   - Hàm dài: run_weekly.run 92 dòng (256-347), run_round.run 57 dòng, build_panel.build 48 dòng. Không hàm nào quá 100 dòng.
6. **Định nghĩa metric (đã kiểm):** WAPE = sum|y-yhat|/sum|y| gộp (tương đương trung bình có trọng số sản lượng của WAPE từng mã, đúng plan); Bias% = sum(yhat-y)/sum|y| (dương = cao); pinball đúng công thức; coverage `y>=lo & y<=hi`; bucket 1-4/5-9/10-13 lấy từ config.HORIZON_BUCKETS, horizon = (ds-cutoff)/7 đúng. Lệch nhỏ: MASE trong leaderboard.py:20 dùng mùa vụ 52 nếu chuỗi > 52 điểm, ngược lại 1, tính từ train tới cutoff đầu (metrics.mase mặc định season=1), nên MASE cho intermittent rất lớn (6–16) và không so được giữa chuỗi; rank_wape ở segment "all" xếp mô hình chạy trên tập chuỗi khác nhau (174 / 1.738 / 1.864 chuỗi), dễ hiểu nhầm. RMSSE không có trong leaderboard.
7. **Conformal cho segment 'short':** cv_selected không có 'short' nên 140 chuỗi dùng bảng toàn cục (conformal.py:101-103), độ phủ chưa đo. P50 item = yhat + scale*r50 (không bằng yhat): 40% dòng FactForecast có p50 = 0 dù yhat > 0 (đúng với dữ liệu 81% tuần bằng 0, nhưng người dùng PBI cần biết P50 khác yhat).
8. **model_version không xác định được code:** run_weekly.py:65-71,316 dùng `git rev-parse HEAD` = 6c75696 (commit khung thư mục), trong khi toàn bộ src/ nằm trong working tree chưa commit. Tái lập sau này cần commit trước khi chạy sản xuất. Cũng TODO(open): chưa lưu hash CSV đầu vào (operations.md).
9. **Khử trùng chưa làm:** 1.419 dòng trùng hoàn toàn (0,6% trong 220.385 dòng) vẫn được cộng vào y (build_panel.py:29). Chưa kiểm chứng mức ảnh hưởng tới sản lượng; đã ghi TODO ở data_dictionary.md:61.
10. **Bảo mật/vận hành:** reports/tables/*.csv (chứa total_qty theo mã) và reports/e2e-plan/* (đã track, nội dung chưa kiểm chứng) sẽ vào git; không có PII trong bảng mới. `git check-ignore`: data/processed/*, experiments/runs/**, .venv bị ignore; reports/tables/series_segments.csv và models/ (thư mục rỗng ngoài .gitkeep) không bị ignore (đúng ý). Chưa có cron (operations.md ghi rõ).

## 4. Soát theo từng mục yêu cầu

- a. Rò rỉ: backtest chỉ dùng ds <= cutoff (kiểm bằng assert và đọc code); ml_features: lag và rolling tính trên lag 1 (mlforecast lag_transforms={1: ...}), scale = trung bình 52 tuần cuối của train, lịch Tết là biến ngoại sinh biết trước (không rò rỉ); KHGH sau HISTORY_END tách riêng, không vào train/backtest (xem BLOCKER); holdout 13 tuần cuối không dùng trong cv/chọn (assert run_round.py:105; thứ tự file đúng); conformal hiệu chỉnh/đo tách theo cutoff nhưng cửa sổ chồng nhau (M6); segment/is_core toàn lịch sử (MINOR 1: 7,7% đổi segment).
- b. Metric: xem MINOR 6.
- c. Ablation static: M2.
- d. Selection: manifest.json segments khớp model_selection.csv đúng tên và trọng số (erratic lgbm_global+auto_arima; intermittent adida+imapa+WindowAverage_4; lumpy adida+tsb+SeasonalNaive; smooth auto_ets+auto_arima+lgbm_global; short WindowAverage_13 đơn), tên lớp trong cv ("WindowAverage_4", "SeasonalNaive") được ánh xạ về registry qua canonical_name/EXTRA_ALIAS (run_weekly.py:84-90), không có mô hình nào lỗi (notes chỉ có cảnh báo lead time). Fallback segment 'short' = WindowAverage_13 (select.py:29, đúng plan). intermittent/lumpy WAPE > 1: M3.
- e. Tết 2027: M1.
- f. FactForecast, quantile, reconcile: M4 (schema đúng, đơn điệu, không âm, yhat cộng dồn khớp, P50 không khớp).
- g. Tái lập: đạt (hash trùng).
- h. Đối chiếu plan: mục 5.
- i. Bảo mật: MINOR 10.
- j. Chất lượng code: MINOR 5.

## 5. Đối chiếu plan G1 đến G8

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| G1 export bổ sung (FactInventoryIssue, phiên bản KHGH, Receipt/OpenInventory/DimWarehouse/BOM...) | TODO(open) | Lý do: cần chủ dữ liệu BravoDW. Chưa thấy file yêu cầu gửi đi trong repo (chưa kiểm chứng việc đã gửi) |
| G1 header, nghĩa cột 7, 8, 9, 14, 17 | TODO(open) | Cột đặt tên `*_unk` trong load.py |
| G1 lịch Việt Nam | PARTIAL | Tết 4 mốc đúng plan, ngày lễ cố định, Giỗ tổ 2024–2026; TODO(open): Giỗ tổ 2027, ngày làm bù, lịch nghỉ khách lớn. calendar.py không được dùng (MINOR 5) |
| G1 load.py, validate.py | DONE | Bỏ cột contact; kiểm schema/ngày/âm/trùng; khoá ngoại và SL×giá có trong validate (chưa đọc kỹ từng quy tắc). Khử trùng: TODO(open) |
| G1 đầu ra parquet + data_dictionary xác nhận | PARTIAL | parquet có; data_dictionary vẫn là "bản nháp" |
| G2 gộp theo tuần nhiều cấp | DONE | item, item×khách, group, TOTAL |
| G2 phân nhóm ADI/CV², series_segments.csv | DONE | Công thức đúng (ADI 1,32; CV² 0,49; < 13 tuần = short); rò rỉ nhẹ (MINOR 1) |
| G2 báo cáo EDA | PARTIAL | reports/eda_raw.md có số đo (Tết, khách, độ phủ KHGH); thiếu notebooks/01_eda_*, reports/figures trống; so sánh KHGH vs thực xuất TODO(open) |
| G2 gate: phạm vi/danh sách chuỗi | TODO(open) | is_core = 99 mã (80% sản lượng) so với ~300 trong plan, chưa thống nhất |
| G3 backtest walk-forward | DONE | 10 cutoff, bước 4 tuần, h = 13, chống rò rỉ có assert |
| G3 phủ Tết | PARTIAL | Tết 2026 phủ; Tết 2025 chưa (cần ~23 cutoff, ghi trong config.py) |
| G3 chỉ số | DONE | WAPE, Bias, MASE, RMSE trong leaderboard; pinball/coverage trong conformal; RMSSE chỉ ở metrics.py |
| G3 mốc Naive/SeasonalNaive/WA4/WA13 | DONE | Thêm Zero |
| G3 KHGH-as-forecast | TODO(open) | Thiếu phiên bản KHGH |
| G3 tái lập bằng một lệnh | DONE | Hash trùng |
| G4 Track A (AutoETS/ARIMA/Theta/CES/MSTL) | DONE | Chạy trên smooth, erratic và core (174–178 chuỗi) |
| G4 Track B (Croston/TSB/ADIDA/IMAPA) | DONE | Trên intermittent, lumpy |
| G4 Track C (timesfm/chronos) | TODO(open) | Cần GPU; chưa chạy thử |
| G4 Track D (LightGBM) | PARTIAL | Chạy; KHGH tương lai là TODO(open); static hỏng (M2); ablation Tết hợp lệ (core 0,618 -> 0,648 khi bỏ Tết) |
| G4 Track E (AutoGluon) | TODO(open) | Chưa chạy thử |
| G4 Track F (hierarchical) | PARTIAL | Bottom-up đúng; MinT là TODO(open) |
| G4 gate (track thắng KHGH ở tầm 5–13 trên 300 mã chính) | TODO(open) | Không đo được; so WA4: auto_ets/auto_arima thắng ~1,6% ở core, LightGBM thua ở core (0,618 vs 0,584) |
| G5 chọn theo segment, ensemble | DONE | Nhưng lợi ích nhỏ, trọng số gần đều (M3) |
| G5 hierarchical sau ghép | PARTIAL | Bottom-up có; MinT TODO(open) |
| G5 holdout 13 tuần cuối một lần | DONE | Chạy với cơ chế chặn chạy lại; kết quả xấu ở segment gián đoạn (M3) |
| G5 model_card.md | DONE | Trung thực về hạn chế; riêng chẩn đoán static sai (M2) |
| G6 conformal | PARTIAL | Có; calibration_coverage.csv cũ (M6); P10 gián đoạn không hiệu chỉnh được |
| G6 định mức đề xuất | PARTIAL | Có, lead time và mức phục vụ là placeholder TODO(open); độ lớn bất thường (M5) |
| G6 mô phỏng thiếu hàng ↔ tồn | TODO(open) | Cần FactInventoryIssue, FactOpenInventory, lead time thật |
| G7 FactForecast schema | DONE (cấp item) | Đúng cột và kiểu; customer_id = -1; cấp mã×khách và group/TOTAL chưa vào bảng (TODO(open) theo khách) |
| G7 ghi BravoDW | TODO(open) | write_to_bravo raise NotImplementedError |
| G7 đề xuất measure Power BI | DONE (đề xuất) | docs/powerbi_integration.md; tên measure thật TODO(open); DemandQty = max(KHGH, P50) hiện thực ở run_weekly.py:251 |
| G7 run_weekly.py | DONE | Tải, kiểm, dự báo, đối chiếu, ghi |
| G8 lịch chạy thứ 2 | PARTIAL | Chỉ tài liệu, chưa cài cron |
| G8 giám sát WAPE/Bias, cảnh báo > 30% | DONE | monitor.py, có test; "thực tế" là KHGH snapshot |
| G8 lưu phiên bản/config/dữ liệu đầu vào | PARTIAL | manifest.json đủ config và thư viện; commit không xác định được code (MINOR 8); hash CSV đầu vào TODO(open) |
| G8 mở rộng NVL qua BOM | TODO(open) | Cần BOM |

## 6. Danh sách TODO(open) tổng hợp, chờ FOMECO/nghiệp vụ

Dữ liệu từ BravoDW/IT:
1. FactInventoryIssue (xuất kho thực): biến mục tiêu thật; hiện y = KHGH snapshot (build_panel.py:5, monitor.py:6, powerbi_integration.md:46).
2. Lịch sử phiên bản KHGH (created_at/version): cần cho mốc KHGH-as-forecast, feature known_plan của LightGBM (ml_global.py:44-48), và đối chiếu "ai hay sửa kế hoạch".
3. FactOpenInventory, DimWarehouse, DimMinStock, DimInventoryCategory, BOM, FactPurchase (G1.3, G6 mô phỏng, G8 NVL).
4. Header cho mọi file và nghĩa cột 7, 8, 9, 14, 17 của DeliveryPlan (đang đặt `*_unk`).
5. Quyết định về 1.419 dòng trùng hoàn toàn và 9.670 dòng trùng khoá (lỗi export hay dòng hợp lệ).
6. Schema đích, quyền ghi, quy ước ghi đè theo run_date cho BravoDW (fact_forecast.py:83-85); tên measure Power BI thật.

Nghiệp vụ (FOMECO):
7. Lead time sản xuất/mua NVL (placeholder 4 tuần ở pipeline_weekly.yaml) và mức phục vụ theo ABC (đề xuất A 95%, B/C 90%).
8. Định nghĩa "nhu cầu thật" (xuất bán hay KHGH sau lần sửa cuối); chu kỳ KHGH và thời điểm chốt cứng.
9. Phạm vi chuỗi chính (is_core 99 mã so với ~300 trong plan); mã × khách (customer_id khác -1) chưa dự báo.
10. Lịch: Giỗ tổ 2027, ngày làm bù, lịch nghỉ Tết thực tế và lịch nghỉ khách lớn (ml_features.py:44, calendar.py:11-13); bổ sung Tết từ 2028.
11. Người dùng cuối của dự báo (dashboard, Excel, ghi ngược Bravo).

Kỹ thuật chờ tài nguyên:
12. Track C (timesfm/chronos, cần GPU) và Track E (AutoGluon, nặng).
13. MinT (cần residual in-sample/CV, hierarchy.py:10-14,75); LightGBM direct vs recursive (ml_global.py:6).
14. Mô phỏng thiếu hàng ↔ tồn kho (simulate_policy, safety_stock.py:134-143); lưu hash CSV đầu vào mỗi tuần; cron/launchd; phủ Tết 2025 trong backtest; 'short' chưa đo được trên cv.

## 7. Việc chưa kiểm chứng
- Nội dung reports/e2e-plan/* (đã track) có chứa dữ liệu nhạy cảm hay không.
- Tác động thực tế của 1.419 dòng trùng lên sản lượng.
- Mức ý nghĩa thống kê của chênh lệch giữa ensemble và mô hình đơn.
- Lợi ích thực của việc sửa static (cần chạy lại Track D, đã không chạy theo giới hạn CPU).
- Tái lập của LightGBM/statsforecast (chỉ kiểm run_baseline).
- holdout_result.csv có đúng là lần chạy duy nhất hay không.
- Quy tắc validate.py (khoá ngoại, SL×giá) chưa đọc từng dòng.

## Đã sửa sau QA (2026-12-14)

Ràng buộc: không chạy lại toàn bộ run_round; chỉ Track D (3 mô hình) trên đúng cutoff/panel round 1, chọn mô hình, holdout, conformal, pipeline. `config.N_JOBS = 4`.

- **M1 Tết: sửa MỘT PHẦN.** Đã thêm `src/models/tet_adjust.py` (TetAdjusted, hệ số theo segment từ train, trung vị qua các năm Tết, không áp LightGBM) và `src.selection.tet_eval` (áp hậu kỳ trên cv). WAPE trên 4 cutoff phủ Tết 2026: 0,692 -> 0,666 (-3,8%); các tuần quanh Tết: 1,052 -> 0,849 (-19%); tất cả cutoff: 0,670 -> 0,659; nên bật cho smooth/erratic/intermittent (lumpy dùng lgbm_global, không áp). Tuần 2027-02-01 TOTAL P50: 2,33 triệu -> 0,14 triệu; tuần 2027-02-08: 2,69 -> 2,54 triệu (gần như không đổi). Để lại: Tết 2027 rơi thứ 7 như Tết 2024 nhưng trung vị 3 năm trộn với 2025/2026 (thứ 4/thứ 3) nên tuần 02-08 chưa giảm và tuần 02-01 có thể bị ép quá thấp (2024: 0,53). TODO(open): hệ số theo thứ trong tuần / lịch nghỉ Tết thật; chỉ phủ Tết 2026 trong backtest.
- **M2 Static: ĐÃ SỬA.** `load_static` đọc đúng cột `unique_id`; test hồi quy `tests/test_static_fix.py` (nunique > 1, dự báo bật/tắt static khác nhau). Track D chạy lại (cv cũ: `cv_before_fix.parquet`): lgbm_global tổng 0,741 -> 0,759 (static hạ intermittent 1,364 -> 1,455 nhưng cải thiện lumpy 1,296 -> 1,164); chẩn đoán cũ trong model_card ("nghi mlforecast") đã sửa. Cảnh báo: rò rỉ nhẹ của abc_class/main_customer_id.
- **M3 Intermittent/lumpy: SỬA QUY TẮC, KHÔNG chọn lại theo holdout.** Thêm `selection.min_gain` = 2% (YAML): ensemble phải thắng đơn >= 2%, mô hình khác baseline phải thắng baseline >= 2%, nếu không dùng baseline. Kết quả: intermittent -> WindowAverage_4 (cv 1,214; holdout 1,277 -> 1,179, ngang baseline); lumpy giữ lgbm_global (cv 1,164, holdout 1,113 -> 1,169 vs WindowAverage_4 1,035: vẫn thua). Holdout đã dùng lần 2 (ghi trong model_card). Để lại: WAPE cấp mã > 1 -> P50 cấp mã không dùng cho quyết định đơn lẻ; dự báo cấp nhóm rồi chia xuống (plan G2): TODO(open).
- **M4 P50 cộng dồn: ĐÃ SỬA.** Bảng group/TOTAL dùng p50 = tổng p50 mã (quantile cấp tổng giữ riêng, thêm p50_own). Trước: item 35,25 / group 32,39 / TOTAL 37,00 triệu (90N); sau: 32,33 / 32,33 / 32,33 triệu (30N 10,88; 60N 21,64; 90N 32,33). Test trong tests/test_pipeline.py. Để lại: group/TOTAL chưa vào FactForecast (chờ chốt quy ước item_id với IT).
- **M5 Tồn an toàn: KHÔNG đổi công thức** (lead time và mức phục vụ chưa chốt). Đã ghi cảnh báo và số đo trước/sau trong docs/operations.md: tổng SS/P50 trong lead time 84% -> 92%, lumpy 2,3 -> 5,8 lần; hướng xử lý (trần theo số tuần, cấp nhóm) là TODO(open).
- **M6 Calibration: ĐÃ SỬA.** Chạy lại conformal trên cv_selected hiện hành; cutoff đo cách cutoff hiệu chỉnh cuối >= 13 tuần (hiệu chỉnh 4 cutoff, đo 3 cutoff); file chồng lắp cũ giữ ở calibration_coverage_overlap.csv. Độ phủ tổng: cov_p90 0,933 (không chồng lắp) vs 0,932 (chồng lắp), cov_p10_p90 0,845 vs 0,844, nên độ lạc quan do chồng lắp nhỏ. Vẫn còn: P10 của intermittent/lumpy không hiệu chỉnh được (cov_p10 0,934/0,838), cv_selected vẫn là cv dùng để chọn mô hình (chưa độc lập).
- Kiểm thử: `.venv/bin/pytest -q` 83 passed. Chạy: `run_weekly` ghi `experiments/runs/20261214_weekly`. Lưu ý kỹ thuật: LightGBM nhiều luồng sau numba trong cùng tiến trình từng segfault trong pytest; test đặt SL_N_JOBS=1 (tests/conftest.py), pipeline thật chạy ổn với N_JOBS=4.
