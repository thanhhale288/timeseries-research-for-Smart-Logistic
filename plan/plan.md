# Kế hoạch end-to-end: Dự báo nhu cầu (time series) cho Smart Logistic, FOMECO

> Phiên bản 0.1 · lập ngày 2026-12-14 · trạng thái: **nháp để cả nhóm góp ý**
> Dựa trên: dữ liệu export BravoDW ngày 2026-12-08 (`docs/data_dictionary.md`), benchmark BT-01, bản research "Dự báo AUTO" và `auto_forecast_demo.py`, tài liệu mô tả Dashboard FOMECO.

---

## 0. Tóm tắt một trang

- **Bài toán:** dự báo **số lượng thành phẩm khách sẽ cần theo tuần, cho từng mã hàng** (và theo khách hàng lớn) trong **30 / 60 / 90 ngày tới**. Kết quả dùng để cấp số liệu cho các chỉ số nhu cầu, thiếu hụt và định mức tồn trên dashboard (`DemandQty_30/60/90`, `RequiredQty_*`, định mức tối thiểu 30N).
- **Vì sao cần:** hiện dashboard coi *kế hoạch giao hàng của khách (KHGH)* là nhu cầu. Nhưng KHGH chỉ nhìn được khoảng 3–4 tuần: tháng 01/2027 trong file mới có khoảng 0,57 triệu sản phẩm, trong khi mức thường là 10–14 triệu/tháng. Vì vậy phần 60–90 ngày gần như trống và cần mô hình dự báo lấp vào.
- **Hướng đi:** đi từ đơn giản đến phức tạp, mỗi bước đều phải thắng được mốc so sánh:
  1. Mốc so sánh: Naive / SeasonalNaive, và **lấy chính KHGH làm dự báo**.
  2. Bộ mô hình thống kê tự động (statsforecast), như `auto_forecast_demo.py`.
  3. Mô hình nền zero-shot (timesfm-3, chronos-2), là 2 mô hình đã thắng ở BT-01.
  4. Mô hình ML toàn cục (LightGBM) **có biến ngoại sinh**: KHGH đã biết trước, lịch Tết, nhóm hàng, khách hàng. Đây là phần BT-01 *chưa kiểm tra*.
  5. Ghép (ensemble) và đối chiếu (reconcile) theo cấp bậc, rồi xuất **dự báo xác suất** (P10–P90) để tính tồn an toàn.
- **Tiêu chí thành công (đề xuất):** trên 300 mã chính (~80% sản lượng), WAPE theo tuần ở tầm 4–13 tuần **thấp hơn ít nhất 15% so với mốc tốt nhất**, |Bias| ≤ 5%, có khoảng tin cậy hiệu chỉnh đúng (mức P90 phủ 85–95% giá trị thực).

---

## 1. Hiện trạng: những gì đã biết

### 1.1 Dữ liệu đang có (chi tiết ở `docs/data_dictionary.md`)
| Bảng | Quy mô | Ghi chú cho dự báo |
|---|---|---|
| DeliveryPlan (KHGH) | 220k dòng, 2024-01 → 2027-04 | Nguồn biến mục tiêu tạm thời. 2.340 mã, 309 khách, có giá và số đơn SO |
| DimItem | 29,7k mã | Nhóm hàng 3 cấp và loại hàng, dùng để phân cấp và làm feature tĩnh |
| DimCustomer | 5,3k đối tác | Loại đối tác, thị trường (ND/XK/FDI) |

### 1.2 Đặc điểm chuỗi (đo trên dữ liệu thật)
- Tổng sản lượng tăng đều: khoảng 9–10 triệu/tháng (2024) lên 11–14 triệu (2026). **Tháng 2 giảm rõ vì Tết.**
- Giao hàng từ thứ 2 đến thứ 7, gần như không giao Chủ nhật. Vì vậy **nên làm việc ở tần suất tuần (W-MON)** thay vì theo ngày.
- **Rất thưa:** trung vị mỗi mã chỉ có 3 ngày phát sinh, và 67% số tuần của một mã bằng 0.
- **Rất tập trung:** khoảng 300 mã (≥ 52 ngày phát sinh) chiếm ~80% sản lượng. Honda VN chiếm 38% giá trị.

### 1.3 Bài học từ nghiên cứu trước
| Nguồn | Kết luận | Áp dụng vào đây |
|---|---|---|
| BT-01 benchmark (28 chuỗi công khai) | timesfm-3 ≈ chronos-2 ≈ auto-arima ≈ auto-ets (WAPE 10,4–10,7%). PatchTST/DLinear kém hẳn. GBDT *chỉ dùng target* thua (0/36 case) | Đưa 4 mô hình này vào danh sách ứng viên, bỏ deep learning tự huấn luyện. GBDT chỉ thử **khi có biến ngoại sinh** |
| BT-01, hạn chế | Mới kiểm tra trên dữ liệu công khai (FRED, giá cổ phiếu) và chỉ dùng target, chưa thử dữ liệu doanh nghiệp | Plan này chính là bước kiểm tra trên dữ liệu thật |
| Research "Dự báo AUTO" | Quy trình gồm: nhiều mô hình tự động, backtest cuộn, chọn mô hình theo từng chuỗi, xuất khoảng tin cậy. Chuỗi gián đoạn dùng Croston/TSB/ADIDA/IMAPA và chấm bằng RMSE thay vì WAPE | Dùng lại `auto_forecast_demo.py` làm khung cho Track A |
| Dashboard FOMECO | Nhu cầu 30/60/90 ngày = cộng dồn KHGH. Định mức tối thiểu đang lấy bằng nhu cầu 30 ngày, vì `MinStockQty` trong BravoDW còn trống | Đầu ra dự báo phải khớp đúng cấu trúc này để thay hoặc bổ sung cho KHGH |

---

## 2. Định nghĩa bài toán (chốt ở Giai đoạn 1)

| Hạng mục | Đề xuất | Cần chốt với ai |
|---|---|---|
| Biến mục tiêu `y` | **Lượng xuất thực tế** (FactInventoryIssue, chứng từ bán hàng) theo mã và tuần. Nếu chưa có thì tạm dùng số lượng KHGH của các ngày đã qua | Kế toán kho / IT Bravo |
| Đơn vị chuỗi (`unique_id`) | Cấp 1: mã hàng. Cấp 2: mã × khách lớn (Honda, Techno, Yamaha…). Cấp tổng: nhóm hàng, toàn công ty | Phòng kinh doanh |
| Tần suất | Tuần, bắt đầu thứ 2 (W-MON) | |
| Tầm dự báo | 13 tuần (≈ 90 ngày), báo cáo riêng cho tuần 1–4 / 5–9 / 10–13 (≈ 30/60/90N) | |
| Ngày chốt dự báo | Sáng thứ 2 hằng tuần, chạy lại toàn bộ | |
| Đầu ra | P50 làm dự báo điểm, kèm P10, P25, P75, P90 (theo hợp đồng 7 quantile của BT-01) | |
| Phạm vi ban đầu | Chỉ **thành phẩm** (1.733 mã có KHGH). Vật tư (NVL) để giai đoạn sau, tính qua BOM | |

**Rủi ro rò rỉ dữ liệu cần lưu ý:** DeliveryPlan là *ảnh chụp mới nhất*. Các dòng quá khứ có thể đã bị sửa theo số thực giao. Nếu dùng KHGH quá khứ làm feature ("khách đã báo trước bao nhiêu") thì phải có **phiên bản KHGH tại từng ngày chốt**, nếu không kết quả backtest sẽ đẹp giả.

---

## 3. Lộ trình theo giai đoạn

Mỗi giai đoạn có **đầu ra** và **cổng qua** rõ ràng: chưa qua cổng thì không sang giai đoạn sau.

```
G1 Dữ liệu ─► G2 EDA & phân nhóm ─► G3 Mốc so sánh & khung backtest ─► G4 Các track mô hình
   ─► G5 Chọn mô hình & ghép ─► G6 Xác suất → tồn an toàn ─► G7 Tích hợp dashboard ─► G8 Vận hành
```

### G1. Thu thập và hợp đồng dữ liệu (tuần 1–2)
**Việc cần làm**
- [ ] Gửi yêu cầu export thêm (theo thứ tự ưu tiên):
  1. **FactInventoryIssue** (phiếu xuất): ngày, mã, kho, khách, số lượng, loại chứng từ. Đây là biến mục tiêu thật.
  2. **Lịch sử phiên bản KHGH**: mỗi lần khách gửi hoặc sửa kế hoạch, kèm ngày tạo (`created_at` / `version`).
  3. FactInventoryReceipt, FactOpenInventory, DimWarehouse, DimMinStock, DimInventoryCategory (ABC/XYZ/FSN), BOM, FactPurchase.
  4. **Header cho mọi file** và xác nhận ý nghĩa cột 7, 8, 9, 14, 17 của DeliveryPlan.
- [ ] Tự dựng bảng lịch Việt Nam: Tết âm lịch (2024-02-10, 2025-01-29, 2026-02-17, 2027-02-06), các ngày lễ, tuần làm bù, và lịch nghỉ của khách lớn nếu có.
- [ ] Viết `src/data/load.py`: đọc CSV không header, gán tên cột theo data dictionary, ép kiểu, **bỏ cột thông tin cá nhân** (DimCustomer cột 6).
- [ ] Viết `src/data/validate.py`: kiểm tra schema, khoá ngoại, ngày, số âm, trùng lặp; kiểm tra số lượng × đơn giá = thành tiền.

**Đầu ra:** `data/processed/*.parquet` + `docs/data_dictionary.md` bản đã được xác nhận.
**Cổng qua:** có biến mục tiêu được nhóm đồng ý (lượng xuất thực tế, hoặc KHGH với hạn chế đã ghi rõ).

### G2. EDA và phân nhóm chuỗi (tuần 2–3)
**Việc cần làm** (`notebooks/01_eda_*.ipynb`)
- [ ] Gộp theo tuần ở các cấp: tổng → nhóm hàng → mã → mã × khách.
- [ ] Phân tích xu hướng, mùa vụ tuần/tháng, hiệu ứng Tết, chuỗi bị gián đoạn, mã mới và mã đã ngừng.
- [ ] **So sánh KHGH với thực xuất** (nếu có G1.1): lệch bao nhiêu, ở tầm nào, khách nào hay sửa kế hoạch.
- [ ] Phân nhóm từng chuỗi theo **ADI / CV²** (Syntetos–Boylan), kết hợp ABC theo giá trị:

| Nhóm | Điều kiện | Hướng mô hình |
|---|---|---|
| Đều (smooth) | ADI < 1,32 & CV² < 0,49 | ETS/ARIMA, foundation, LightGBM |
| Biến động (erratic) | ADI < 1,32 & CV² ≥ 0,49 | Như trên, ưu tiên dự báo xác suất |
| Gián đoạn (intermittent) | ADI ≥ 1,32 & CV² < 0,49 | Croston / TSB / ADIDA / IMAPA |
| Cục (lumpy) | ADI ≥ 1,32 & CV² ≥ 0,49 | TSB, chronos-2, hoặc dự báo ở cấp nhóm rồi chia xuống |
| Quá ngắn / mới | < 13 tuần lịch sử | Mô hình nền zero-shot, hoặc lấy tỷ lệ từ nhóm hàng |

**Đầu ra:** `reports/tables/series_segments.csv` và một báo cáo EDA ngắn.
**Cổng qua:** cả nhóm thống nhất phạm vi (bao nhiêu mã, ở cấp nào) và danh sách chuỗi cho từng nhóm.

### G3. Mốc so sánh và khung đánh giá (tuần 3–4)
**Giao thức backtest** (giữ đúng giao thức của BT-01 để so sánh được):
- Walk-forward, cửa sổ mở rộng, **≥ 8 lần cắt**, mỗi lần cách nhau 4 tuần, tầm dự báo h = 13 tuần.
- Mỗi lần cắt chỉ được dùng dữ liệu ≤ ngày cắt. Feature lấy từ KHGH phải là **phiên bản KHGH tại ngày cắt**.
- Các lần cắt nên phủ ít nhất một mùa Tết (01–02/2025 và 02/2026).

**Chỉ số đo**
| Chỉ số | Dùng cho |
|---|---|
| WAPE (tổng theo mã, rồi tính trung bình có trọng số sản lượng) | Chỉ số chính, đồng bộ với BT-01 |
| Bias % | Phát hiện dự báo cao/thấp có hệ thống, rất quan trọng cho tồn kho |
| MASE / RMSSE | So sánh giữa các chuỗi có quy mô khác nhau |
| RMSE | Xếp hạng trong nhóm gián đoạn (WAPE ưu ái dự báo toàn số 0) |
| Pinball loss, độ phủ P10–P90 | Đánh giá dự báo xác suất |
| WAPE theo nhóm tầm 1–4 / 5–9 / 10–13 tuần | Khớp với 30/60/90N trên dashboard |

**Các mốc so sánh**
- Naive, SeasonalNaive (52 tuần), WindowAverage (4 và 13 tuần).
- **KHGH-as-forecast:** dùng lượng KHGH đã biết tại ngày cắt, phần chưa có kế hoạch thì điền 0 hoặc trung bình. Đây là cách công ty đang làm, **mô hình nào không thắng mốc này thì không có giá trị nghiệp vụ.**

**Đầu ra:** `src/evaluation/backtest.py`, `src/evaluation/metrics.py`, `experiments/configs/baseline_*.yaml`, bảng `reports/tables/leaderboard_baseline.csv`.
**Cổng qua:** chạy lại được bằng một lệnh, ra cùng một kết quả (seed cố định).

### G4. Các track mô hình (tuần 4–8, các track làm song song được)

| Track | Mô hình | Thư viện | Ghi chú |
|---|---|---|---|
| **A. Thống kê tự động** | AutoETS, AutoARIMA, AutoTheta, AutoCES, MSTL | statsforecast | Mở rộng từ `auto_forecast_demo.py` sang dữ liệu tuần, mùa vụ 52 |
| **B. Chuỗi gián đoạn** | CrostonOptimized, TSB, ADIDA, IMAPA | statsforecast | Chỉ chạy cho nhóm gián đoạn và cục |
| **C. Mô hình nền zero-shot** | timesfm-3, chronos-2 (có thể thêm chronos-2 dùng covariate) | timesfm, chronos-forecasting | Danh mục đã chọn ở BT-01. Cần GPU. Thử độ dài context 512 và 1024 |
| **D. ML toàn cục có biến ngoại sinh** | LightGBM / CatBoost, một mô hình cho mọi chuỗi | mlforecast | Feature: lag, rolling, **KHGH đã biết cho các tuần tới**, tuần trước/sau Tết, nhóm hàng, khách, loại hàng, giá bán. Đây là giả thuyết chính mà BT-01 chưa kiểm tra |
| **E. AutoML đối chứng** | AutoGluon-TimeSeries (preset medium) | autogluon | Mốc "một lệnh fit()" để kiểm tra các track tự làm |
| **F. Phân cấp** | Đối chiếu bottom-up, MinT giữa mã → nhóm → tổng | hierarchicalforecast | Để số cộng dồn khớp nhau ở mọi cấp trên dashboard |

**Quy tắc chung**
- Mỗi lần chạy có một file config trong `experiments/configs/` và kết quả được ghi vào `experiments/runs/<ngày>_<tên>/`.
- Không dùng deep learning tự huấn luyện (LSTM, PatchTST, TFT), vì BT-01 cho thấy kém và tốn kém. Chỉ xem lại nếu dữ liệu tăng nhiều.
- Ghi chép kết quả thử feature (ablation) cho Track D: bỏ KHGH đi thì mất bao nhiêu, bỏ lịch Tết thì mất bao nhiêu.

**Đầu ra:** leaderboard theo nhóm chuỗi × tầm dự báo (`reports/tables/leaderboard_round1.csv`).
**Cổng qua:** ít nhất một track thắng mốc KHGH-as-forecast trên nhóm 300 mã chính ở tầm 5–13 tuần.

### G5. Chọn mô hình và ghép (tuần 8–9)
- [ ] Chọn mô hình **theo nhóm chuỗi** (không chọn riêng từng chuỗi khi chuỗi ngắn, để tránh chọn trúng nhờ may mắn).
- [ ] Thử ghép: trung bình đơn giản top 2–3, rồi trung bình có trọng số theo lỗi backtest. Mô hình ghép chỉ được giữ khi thắng mô hình tốt nhất đơn lẻ.
- [ ] Đối chiếu phân cấp (Track F) sau khi ghép.
- [ ] Kiểm tra lại trên **một giai đoạn giữ riêng chưa từng dùng** (ví dụ 13 tuần cuối cùng có dữ liệu thật), chỉ chạy một lần.

**Đầu ra:** `docs/model_card.md` gồm mô hình nào cho nhóm nào, lỗi kỳ vọng và giới hạn.

### G6. Từ dự báo xác suất đến tồn an toàn (tuần 9–10)
- [ ] Hiệu chỉnh quantile (conformal prediction trên phần dư backtest) để P90 phủ đúng khoảng 90%.
- [ ] Tính định mức đề xuất cho mỗi mã: *nhu cầu dự báo trong lead time (P50)* + *tồn an toàn = P(mức phục vụ) − P50*, theo mức phục vụ do nghiệp vụ chọn (ví dụ 95% cho nhóm A, 90% cho nhóm B/C).
- [ ] Mô phỏng ngược trên dữ liệu 2025–2026: nếu dùng định mức này thì bao nhiêu lần thiếu hàng, tồn trung bình bao nhiêu, so với cách hiện tại (định mức = KHGH 30 ngày).

**Đầu ra:** bảng so sánh *thiếu hàng ↔ tồn kho* giữa cách hiện tại và cách mới. Đây là con số để thuyết phục phía doanh nghiệp.

### G7. Tích hợp với dashboard (tuần 10–12)
- [ ] Bảng đầu ra `FactForecast` (ghi vào BravoDW hoặc một schema riêng):

| Cột | Kiểu | Ghi chú |
|---|---|---|
| run_date | date | ngày chốt dự báo |
| item_id, customer_id | int | customer_id = -1 nếu ở cấp mã |
| week_start | date | tuần được dự báo |
| horizon_week | int | 1..13 |
| p10, p25, p50, p75, p90 | float | số lượng |
| model_name, model_version | text | để truy vết |

- [ ] Đề xuất thay đổi measure trong Power BI: `DemandQty_30/60/90` = max(KHGH đã chốt, dự báo P50); thêm trang "Dự báo vs KHGH vs Thực xuất".
- [ ] Viết pipeline `src/pipeline/run_weekly.py`: tải dữ liệu → kiểm tra → dự báo → đối chiếu → ghi FactForecast.

### G8. Vận hành và giám sát (từ tuần 12)
- [ ] Lịch chạy: thứ 2 hằng tuần (cron hoặc orchestrator). Chạy lại backtest và chọn lại mô hình mỗi tháng.
- [ ] Giám sát: WAPE và Bias của tuần vừa qua theo nhóm; cảnh báo khi WAPE tăng > 30% so với mức backtest hoặc khi dữ liệu đầu vào lệch schema.
- [ ] Lưu phiên bản mô hình, config và dữ liệu đầu vào cho mỗi lần chạy để tái lập được.
- [ ] Giai đoạn mở rộng: dự báo NVL qua BOM (nhu cầu thành phẩm × định mức), gợi ý đơn mua theo nhà cung cấp.

---

## 4. Lịch dự kiến

| Tuần (bắt đầu) | Giai đoạn | Mốc kiểm tra |
|---|---|---|
| 1–2 (14/12/2026) | G1 Dữ liệu | Có data export bổ sung + data dictionary đã xác nhận |
| 2–3 | G2 EDA & phân nhóm | Báo cáo EDA, bảng phân nhóm |
| 3–4 | G3 Mốc so sánh & backtest | Leaderboard mốc so sánh, có KHGH-as-forecast |
| 4–8 | G4 Các track A–F | Leaderboard round 1 |
| 8–9 | G5 Chọn & ghép | Model card, kết quả trên giai đoạn giữ riêng |
| 9–10 | G6 Tồn an toàn | Mô phỏng thiếu hàng ↔ tồn kho |
| 10–12 | G7 Tích hợp | FactForecast + trang dashboard bản demo |
| 12+ | G8 Vận hành | Chạy tự động hằng tuần, có giám sát |

> Tuần 6–7 (cuối 01 – đầu 02/2027) trùng Tết Đinh Mùi 2027 (06/02/2027). Nên dồn việc cần trao đổi với doanh nghiệp vào trước đó, và tận dụng Tết như một bài kiểm tra thật cho mô hình.

---

## 5. Gắn với cấu trúc repo

| Giai đoạn | Thư mục / file |
|---|---|
| G1 | `src/data/`, `docs/data_dictionary.md`, `data/processed/` (không push) |
| G2 | `notebooks/01_eda_*`, `reports/figures/`, `reports/tables/series_segments.csv` |
| G3 | `src/evaluation/`, `experiments/configs/baseline_*.yaml` |
| G4 | `src/features/`, `src/models/`, `notebooks/02_* … 04_*`, `experiments/` |
| G5–G6 | `docs/model_card.md`, `reports/tables/leaderboard_*.csv` |
| G7–G8 | `src/pipeline/` (sẽ thêm), `tests/` |
| Tài liệu tham khảo | `docs/literature/` (tóm tắt BT-01, research AUTO) |

---

## 6. Rủi ro và cách xử lý

| Rủi ro | Ảnh hưởng | Cách xử lý |
|---|---|---|
| Không lấy được phiếu xuất thực tế | Chỉ dự báo được "khách sẽ đặt", không phải "khách sẽ nhận" | Tạm dùng KHGH và ghi rõ giới hạn; ưu tiên số 1 ở G1 |
| Không có lịch sử phiên bản KHGH | Feature KHGH bị rò rỉ, backtest đẹp giả | Chỉ dùng KHGH làm feature cho các tuần đã có kế hoạch; hoặc bắt đầu lưu snapshot hằng tuần từ bây giờ |
| Phụ thuộc vài khách lớn (Honda 38%) | Một quyết định của khách làm lệch toàn bộ | Tách chuỗi theo khách lớn; theo dõi Bias riêng cho từng khách |
| Đa số mã thưa / mới | Lỗi cao, chọn mô hình không ổn định | Chọn mô hình theo nhóm; dự báo ở cấp nhóm rồi chia xuống; dùng mô hình nền zero-shot |
| Mô hình nền cần GPU | Chi phí vận hành | Track A/B/D chạy CPU. Chỉ giữ Track C nếu thắng đủ rõ |
| Thay đổi cấu trúc dữ liệu từ Bravo | Pipeline gãy | `validate.py` dừng sớm và báo lỗi rõ ràng |

---

## 7. Câu hỏi mở cần chốt với FOMECO

1. Lượng nào là "nhu cầu thật": lượng xuất bán (chứng từ HD), hay lượng KHGH sau lần sửa cuối?
2. KHGH được khách gửi theo chu kỳ nào? Bao lâu thì "chốt cứng"? Bravo có lưu các phiên bản cũ không?
3. Ý nghĩa của các cột 7, 8, 9, 14, 17 trong DeliveryPlan (mã model xe? đã giao? PO khách? khu vực VP/HN/OTO?).
4. Lead time sản xuất của thành phẩm và lead time mua NVL là bao lâu? Tầm dự báo cần dài hơn mức này.
5. Mức phục vụ mong muốn cho từng nhóm hàng/khách?
6. Kết quả dự báo sẽ được ai dùng, ở đâu (dashboard, file Excel, ghi ngược vào Bravo)?
