# EDA bản thô (số đo được)

Nguồn: DeliveryPlan snapshot 2026-12-08, chỉ Thành phẩm (DimItem.item_type_id=1). Lịch sử = tuần <= 2026-11-30. Tạo bởi script, không phỏng đoán.

## 0. Chất lượng dữ liệu (validate_delivery_plan)

- dòng trùng hoàn toàn: 1419
- trùng theo khoá (ngày, khách, mã, SO, SL, giá): 9670

Dòng thô 220,385; dòng Thành phẩm 218,740 (2,118 mã). Ghi chú: item_type_id=1 là "Thành phẩm", =2 là "Vật tư hàng hóa" (data_dictionary.md ghi ngược).

## 1. Số chuỗi mỗi cấp

| cấp | số chuỗi | số dòng panel | tỉ lệ tuần = 0 |
|---|---|---|---|
| item | 2115 | 218270 | 0.81 |
| item×customer | 4601 | 386833 | 0.88 |
| group | 8 | 1134 | 0.24 |
| total | 1 | 153 | 0.01 |

Tuần panel total: 2024-01-01 -> 2026-11-30 (153 tuần).

## 2. Phân nhóm (cấp item)

| segment | số_mã | tổng_SL | tỉ_trọng_SL |
|---|---|---|---|
| erratic | 19 | 8,718,531.00 | 0.02 |
| intermittent | 1452 | 134,035,178.32 | 0.37 |
| lumpy | 392 | 22,310,463.32 | 0.06 |
| short | 140 | 431,981.00 | 0.00 |
| smooth | 112 | 193,383,073.00 | 0.54 |

ABC (giá trị = tổng SL × đơn giá TB): {'C': 1824, 'B': 181, 'A': 110}.

is_core: ngưỡng cộng dồn tỉ trọng sản lượng < 80% (tính trước mã đó) -> 99 mã, chiếm 80.1% sản lượng. 300 mã lớn nhất chiếm 95.7%. (Con số "~300 mã ≈ 80%" trong plan không khớp: 80% đạt ở 99 mã.)

## 3. Sản lượng (KHGH) theo năm

| ds | tổng SL | số tuần |
|---|---|---|
| 2024 | 114,193,941.70 | 53 |
| 2025 | 118,258,724.00 | 52 |
| 2026 | 126,426,560.94 | 48 |

Theo tháng (SL, theo tuần có ngày thứ 2 trong tháng; 2026 tới tuần 30/11):

| tháng | 2024 | 2025 | 2026 |
|---|---|---|---|
| 1 | 10,829,361.00 | 7,454,215.00 | 11,314,941.00 |
| 2 | 5,209,444.00 | 9,574,598.00 | 8,854,683.00 |
| 3 | 8,113,051.00 | 11,397,555.00 | 13,660,387.00 |
| 4 | 10,277,187.00 | 7,954,935.00 | 9,014,565.00 |
| 5 | 7,282,096.00 | 9,223,795.00 | 12,421,871.00 |
| 6 | 9,170,978.00 | 12,139,736.00 | 12,447,831.00 |
| 7 | 11,534,260.00 | 8,837,265.00 | 10,112,917.00 |
| 8 | 9,031,306.00 | 8,637,329.00 | 10,939,555.00 |
| 9 | 10,598,493.00 | 10,394,336.00 | 11,156,857.00 |
| 10 | 8,779,053.00 | 9,494,097.00 | 11,929,844.00 |
| 11 | 10,079,327.00 | 10,372,108.00 | 14,573,109.00 |
| 12 | 13,289,385.00 | 12,778,755.00 | nan |

## 4. Hiệu ứng Tết (SL tổng / trung bình 3–10 tuần quanh Tết cùng năm)

| tuần Tết | SL tuần Tết | TB 3–10 tuần quanh Tết | tỉ lệ | tuần -2 | tuần -1 | tuần +1 | tuần +2 |
|---|---|---|---|---|---|---|---|
| 2024-02-05 | 1,130,417.50 | 2,129,193.47 | 0.53 | 0.83 | 1.40 | 0.03 | 0.88 |
| 2025-01-27 | 0.00 | 2,422,161.08 | 0.00 | 1.10 | 0.91 | 1.12 | 0.98 |
| 2026-02-16 | 0.00 | 2,555,119.00 | 0.00 | 1.28 | 1.14 | 1.05 | 1.16 |

Lưu ý: dữ liệu bắt đầu 2024-01-02; Tết 2024 (tuần 2024-02-05) có ~ 10 tuần trước nhưng KHGH có thể thiếu đầu kỳ.

## 5. Tỉ trọng top khách (lịch sử, Thành phẩm)

| customer_name | SL | tỉ trọng SL |
|---|---|---|
| CÔNG TY HONDA VIỆT NAM | 206,504,003.00 | 0.58 |
| HANWA CO., LTD JAPAN | 14,932,742.00 | 0.04 |
| JIANGSU HONGBAO HARDWARE CO.,LTD | 12,063,465.00 | 0.03 |
| Công ty TNHH TECHNO ASSOCIE Việt Nam | 10,703,492.00 | 0.03 |
| Công ty TNHH Musashi Auto parts Việt Nam | 10,506,643.00 | 0.03 |
| Công ty TNHH YAMAHA MOTOR Việt Nam | 9,786,159.00 | 0.03 |
| Công ty TNHH công nghiệp KYB Việt Nam | 7,892,481.00 | 0.02 |
| Công ty Cổ phần Sản xuất và Kinh doanh VinFast | 7,880,153.00 | 0.02 |

Số khách: 256. Top 5 chiếm 71.0% SL; khách đầu theo giá trị: CÔNG TY HONDA VIỆT NAM 43.9%. Khách chính mỗi mã (static_item) có tỉ trọng TB 0.95, trung vị 1.00.

## 6. Độ phủ KHGH tương lai (ngày giao >= 2026-12-07)

| delivery_date | SL_triệu | số_dòng | số_mã |
|---|---|---|---|
| 2026-12 | 8.22 | 4845 | 318 |
| 2027-01 | 0.57 | 120 | 30 |
| 2027-02 | 0.26 | 28 | 25 |
| 2027-03 | 0.44 | 31 | 25 |
| 2027-04 | 0.40 | 31 | 25 |

6 tháng lịch sử gần nhất (SL triệu, theo ngày giao):

| delivery_date | SL_triệu |
|---|---|
| 2026-07 | 11.54 |
| 2026-08 | 9.76 |
| 2026-09 | 10.92 |
| 2026-10 | 13.51 |
| 2026-11 | 12.17 |
| 2026-12 | 2.41 |

future_plan_item: 803 dòng (mã×tuần), ds 2026-12-07 -> 2027-03-29, tổng 9.88 triệu.

## 7. Chiều dài lịch sử cấp item

| index | n_weeks |
|---|---|
| count | 2,115.00 |
| mean | 103.20 |
| std | 48.90 |
| min | 1.00 |
| 25% | 67.00 |
| 50% | 119.00 |
| 75% | 146.00 |
| max | 153.00 |
