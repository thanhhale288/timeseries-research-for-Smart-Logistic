# Tích hợp Power BI (G7) - đề xuất

Nguồn: bảng `FactForecast` (đang ghi ra `experiments/runs/<YYYYMMDD>_weekly/fact_forecast.parquet|csv`).
TODO(open): ghi vào BravoDW chưa làm (`write_to_bravo`), cần schema đích và quyền ghi.

Cột: `run_date, item_id, customer_id (-1 = cấp mã), week_start, horizon_week (1..13), p10, p25, p50, p75, p90, model_name, model_version`.
Quan hệ: `FactForecast[item_id]` -> `DimItem[item_id]`; `FactForecast[week_start]` -> bảng lịch (thứ 2 đầu tuần).
Chỉ lấy lần chạy mới nhất (measure `LatestRun` bên dưới).

## Measure DAX đề xuất

```dax
LatestRun = CALCULATE ( MAX ( FactForecast[run_date] ), ALL ( FactForecast ) )

-- Tổng P50 trong N tuần đầu của lần chạy mới nhất
P50_Nweeks (tham số N) =
CALCULATE (
    SUM ( FactForecast[p50] ),
    FactForecast[run_date] = [LatestRun],
    FactForecast[horizon_week] <= N
)

Forecast_P50_30 = CALCULATE ( SUM ( FactForecast[p50] ), FactForecast[run_date] = [LatestRun], FactForecast[horizon_week] <= 4 )
Forecast_P50_60 = CALCULATE ( SUM ( FactForecast[p50] ), FactForecast[run_date] = [LatestRun], FactForecast[horizon_week] <= 9 )
Forecast_P50_90 = CALCULATE ( SUM ( FactForecast[p50] ), FactForecast[run_date] = [LatestRun], FactForecast[horizon_week] <= 13 )

-- KHGH đã chốt: measure hiện có trong dashboard (ví dụ DemandQty_30 cũ). Đặt tên mới để so sánh.
KHGH_30 = [DemandQty_30_hien_tai]   -- TODO(open): tên measure thật trong model Power BI

-- Đề xuất theo plan G7: max theo TỪNG MÃ rồi cộng, không phải max của tổng
DemandQty_30 = SUMX ( VALUES ( DimItem[item_id] ), MAX ( [KHGH_30], [Forecast_P50_30] ) )
DemandQty_60 = SUMX ( VALUES ( DimItem[item_id] ), MAX ( [KHGH_60], [Forecast_P50_60] ) )
DemandQty_90 = SUMX ( VALUES ( DimItem[item_id] ), MAX ( [KHGH_90], [Forecast_P50_90] ) )
```

Lưu ý: tổng P50 từng tuần của mã gián đoạn thường thấp hơn nhu cầu trung bình (nhiều tuần P50 = 0).
Nếu dùng làm định mức nên xem thêm `safety_stock.csv` (P50 + tồn an toàn theo cửa sổ lead time).
`KHGH` hiện là ảnh chụp mới nhất, chưa có lịch sử phiên bản.

## Cộng dồn giữa các cấp: P50 cộng được, quantile thì không

- `forecast_aggregate.parquet` (cấp group `G:<group_id>` và `TOTAL`): cột `p50` = TỔNG `p50` cấp mã (đã reconcile bottom-up), nên tổng P50 item = tổng P50 group = TOTAL (có test). Dùng cột này cho thẻ/biểu đồ tổng.
- `p10, p25, p75, p90` ở bảng group/TOTAL là quantile hiệu chỉnh RIÊNG cho cấp đó (conformal trên phần dư đã cộng dồn): KHÔNG bằng tổng quantile cấp mã (quantile không cộng dồn; tổng P90 mã luôn lớn hơn P90 của tổng). Nếu p50 cộng dồn vượt ra ngoài p25/p75 của cấp đó thì p25/p75 được kéo về p50 để giữ thứ tự đơn điệu.
- `p50_own` giữ P50 hiệu chỉnh riêng của cấp tổng (để đối chiếu; không cộng dồn, thường cao hơn tổng P50 mã vì P50 mã gián đoạn bị kéo về 0).
- Dải P10-P90 trên dashboard: vẽ ở đúng cấp đang hiển thị, đừng cộng P10/P90 của các mã.

## Trang "Dự báo vs KHGH vs Thực xuất"

- Slicer: nhóm hàng (group/parent group), segment, ABC, mã hàng.
- Biểu đồ đường theo `week_start`: P50 (đường), vùng P10-P90 (dải), KHGH (đường), Thực xuất (cột).
- Thẻ: Forecast_P50_30/60/90, KHGH_30/60/90, DemandQty_30/60/90, chênh lệch %.
- Bảng theo mã: lấy từ `comparison_vs_khgh.csv` (`khgh_*`, `p50_*`, `demand_qty_*`).
- Thực xuất: TODO(open) chưa có FactInventoryIssue. Tạm thời không vẽ cột thực xuất, hoặc dùng KHGH snapshot
  các tuần quá khứ và ghi rõ nhãn "KHGH, chưa phải thực xuất".
- Thẻ giám sát (G8): WAPE/Bias tuần vừa qua theo segment (từ `src.monitoring.monitor`).
