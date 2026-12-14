# Từ điển dữ liệu (bản nháp)

Nguồn: export từ kho BravoDW (SQL Server) của FOMECO, chốt lúc 2026-12-08 16:00. Ba file nằm ở `../data/` (ngoài repo).
**Các file CSV không có dòng tiêu đề**, nên phải đọc bằng `pd.read_csv(..., header=None)`. Tên cột bên dưới là **suy đoán** từ dữ liệu, cần người nắm hệ thống Bravo xác nhận (cột có dấu ❓).

## DeliveryPlan.csv: kế hoạch giao hàng (KHGH, FactDeliveryPlan), 220.385 dòng × 19 cột
| # | Tên đề xuất | Ghi chú |
|---|---|---|
| 0 | delivery_date | 2024-01-02 → 2027-04-01, có 953 ngày khác nhau; gần như không có Chủ nhật |
| 1 | customer_id | khoá sang DimCustomer cột 0 |
| 2 | customer_code | KHxxxxx |
| 3 | customer_name | 309 khách; riêng Honda VN chiếm ~38% giá trị |
| 4 | item_id | khoá sang DimItem cột 0 (khớp 100%) |
| 5 | item_code | 2.340 mã |
| 6 | item_name | |
| 7 | ❓ mã model/dòng xe | 06AF, 06DCC… (27% rỗng) |
| 8 | ❓ mã phụ | 9204, V2AF06… (20% rỗng) |
| 9 | ❓ (luôn = 0) | có thể là SL đã giao |
| 10 | quantity | **biến mục tiêu**; trung vị 600, max 380.000 |
| 11 | unit_price | |
| 12 | amount | = quantity × unit_price (đúng 99,99% số dòng) |
| 13 | so_number | số đơn bán (…SO), 9.348 đơn |
| 14 | ❓ customer_po | 86% rỗng |
| 15–16 | (gần như rỗng) | bỏ |
| 17 | ❓ khu vực/bộ phận | VP / HN / OTO (25% rỗng) |
| 18 | snapshot_ts | thời điểm export |

## DimItem.csv: danh mục mã hàng, 29.739 dòng × 16 cột
| # | Tên đề xuất | Ghi chú |
|---|---|---|
| 0 | item_id | |
| 1–2 | group_id, group_name | nhóm hàng cấp chi tiết (137 nhóm) |
| 3–4 | parent_group_id, parent_group_name | 25 nhóm (Thành phẩm, Hàng nội địa, NVL chính…) |
| 5–6 | top_group_id, top_group_name | 12 nhóm |
| 7 | item_code | |
| 8 | item_name | |
| 9 | uom | đơn vị tính (Cái, Kg…) |
| 10–11 | item_type_id, item_type_name | 0/1/2: Dịch vụ / Vật tư hàng hoá / Thành phẩm |
| 12–13 | account_code, account_name | tài khoản kế toán 152x/153x/155x |
| 14 | ❓ standard_price | 47% rỗng |
| 15 | snapshot_ts | |

## DimCustomer.csv: đối tác, 5.293 dòng × 15 cột
| # | Tên đề xuất | Ghi chú |
|---|---|---|
| 0 | customer_id | |
| 1–2 | partner_group_id, partner_group_name | Khách hàng / NCC / FDI / Nội bộ… (63% rỗng) |
| 3 | customer_code | |
| 4 | customer_name | |
| 5 | address | |
| 6 | contact | email/SĐT, **dữ liệu cá nhân, không đưa lên repo** |
| 7, 11 | partner_type | Cá nhân / Tổ chức / Trong tập đoàn / Khách lẻ |
| 8–10, 12 | ❓ phân loại phụ | phần lớn rỗng; cột 12 = ND / XKTT / XKGT / FDI (thị trường?) |
| 13 | ❓ mã cũ | |
| 14 | snapshot_ts | |

## Phát hiện bổ sung khi build bản thô (G1–G2)
- **DimItem.item_type_id: 1 = Thành phẩm, 2 = Vật tư hàng hóa, 0 = Dịch vụ** (bảng trên ghi ngược thứ tự 1/2). Kiểm tra trên dữ liệu: id 1 có 4.204 mã, id 2 có 25.501 mã. Code lọc theo id = 1 và assert tên = "Thành phẩm".
- DimItem thật có 29.740 dòng (bảng trên ghi 29.739); DimCustomer 5.293 dòng. Sau khi bỏ cột 6 (contact) còn 14 cột.
- DeliveryPlan: 218.740 / 220.385 dòng là Thành phẩm (2.118 mã, 256 khách); 1.644 dòng Vật tư hàng hóa, 1 dòng Dịch vụ.
- Có 1.419 dòng trùng hoàn toàn và 9.670 dòng trùng theo (ngày, khách, mã, SO, SL, giá). Chưa rõ là dòng đơn hợp lệ lặp hay lỗi export, nên chưa khử trùng (xem TODO mở).
- KHGH sau 2026-12-07 rất mỏng: tháng 01/2027 chỉ 0,57 triệu (120 dòng, 30 mã), so với 12–13 triệu/tháng lịch sử.
- Tuần Tết 2025-01-27 và 2026-02-16 có sản lượng = 0.
