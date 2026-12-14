// Số liệu thật tính từ ../data/*.csv (export BravoDW 08/12/2026) bằng analysis.py, backtest.py, interval.py (statsforecast 2.1.1).
const DATA = {"vis":{"labels":["2026-12-07","2026-12-14","2026-12-21","2026-12-28","2027-01-04","2027-01-25","2027-02-01","2027-03-01","2027-03-29"],"qty":[2.801,2.091,2.038,1.743,0.562,0.003,0.26,0.437,0.402],"avg2026":2.854,"pct":[98.2,73.3,71.4,61.1,19.7,0.1,9.1,15.3,14.1]},"monthly":{"labels":["2024-01","2024-02","2024-03","2024-04","2024-05","2024-06","2024-07","2024-08","2024-09","2024-10","2024-11","2024-12","2025-01","2025-02","2025-03","2025-04","2025-05","2025-06","2025-07","2025-08","2025-09","2025-10","2025-11","2025-12","2026-01","2026-02","2026-03","2026-04","2026-05","2026-06","2026-07","2026-08","2026-09","2026-10","2026-11","2026-12","2027-01","2027-02","2027-03","2027-04"],"qty":[10.214,6.204,9.041,9.362,8.881,9.647,11.04,10.321,8.68,11.314,11.081,11.938,9.825,10.411,9.847,9.851,10.326,10.233,10.765,10.193,9.359,11.207,11.285,12.299,12.797,8.961,12.672,11.531,13.406,12.084,12.192,10.103,11.536,14.299,13.087,11.078,0.566,0.26,0.437,0.402]},"cust":{"labels":["Honda VN","Techno Associe","Geo-Gear","Yamaha Motor","Brothers Techno","VinFast","303 khách còn lại"],"share":[37.9,9.5,3.7,3.7,3.5,2.9,38.7]},"dow":[42342,42112,41885,41653,41480,10554,359],"pareto":{"n":[10,25,50,100,200,300,500,1000,1500,2338],"share":[31,49.1,63.3,78.2,90,94.7,98.1,99.9,100,100],"items":2338},"days":{"labels":["1","2–3","4–10","11–52","53–200",">200"],"n":[822,368,379,470,163,138]},"seg":{"cls":["smooth","erratic","intermittent","lumpy","short"],"n":[112,19,744,384,1076],"qty_share":[51.1,2.3,37.9,8,0.7]},"tet":{"2025":[103.2,102.5,103.4,102.3,0,111.5,99.8,106.6,80.7],"2026":[104.4,109.5,118,105,0,100.1,111,85.9,97.1],"labels":["-4","-3","-2","-1","+0","+1","+2","+3","+4"]},"example":{"labels":["2024-01-01","2024-01-08","2024-01-15","2024-01-22","2024-01-29","2024-02-05","2024-02-12","2024-02-19","2024-02-26","2024-03-04","2024-03-11","2024-03-18","2024-03-25","2024-04-01","2024-04-08","2024-04-15","2024-04-22","2024-04-29","2024-05-06","2024-05-13","2024-05-20","2024-05-27","2024-06-03","2024-06-10","2024-06-17","2024-06-24","2024-07-01","2024-07-08","2024-07-15","2024-07-22","2024-07-29","2024-08-05","2024-08-12","2024-08-19","2024-08-26","2024-09-02","2024-09-09","2024-09-16","2024-09-23","2024-09-30","2024-10-07","2024-10-14","2024-10-21","2024-10-28","2024-11-04","2024-11-11","2024-11-18","2024-11-25","2024-12-02","2024-12-09","2024-12-16","2024-12-23","2024-12-30","2025-01-06","2025-01-13","2025-01-20","2025-01-27","2025-02-03","2025-02-10","2025-02-17","2025-02-24","2025-03-03","2025-03-10","2025-03-17","2025-03-24","2025-03-31","2025-04-07","2025-04-14","2025-04-21","2025-04-28","2025-05-05","2025-05-12","2025-05-19","2025-05-26","2025-06-02","2025-06-09","2025-06-16","2025-06-23","2025-06-30","2025-07-07","2025-07-14","2025-07-21","2025-07-28","2025-08-04","2025-08-11","2025-08-18","2025-08-25","2025-09-01","2025-09-08","2025-09-15","2025-09-22","2025-09-29","2025-10-06","2025-10-13","2025-10-20","2025-10-27","2025-11-03","2025-11-10","2025-11-17","2025-11-24","2025-12-01","2025-12-08","2025-12-15","2025-12-22","2025-12-29","2026-01-05","2026-01-12","2026-01-19","2026-01-26","2026-02-02","2026-02-09","2026-02-16","2026-02-23","2026-03-02","2026-03-09","2026-03-16","2026-03-23","2026-03-30","2026-04-06","2026-04-13","2026-04-20","2026-04-27","2026-05-04","2026-05-11","2026-05-18","2026-05-25","2026-06-01","2026-06-08","2026-06-15","2026-06-22","2026-06-29","2026-07-06","2026-07-13","2026-07-20","2026-07-27","2026-08-03","2026-08-10","2026-08-17","2026-08-24","2026-08-31","2026-09-07","2026-09-14","2026-09-21","2026-09-28","2026-10-05","2026-10-12","2026-10-19","2026-10-26","2026-11-02","2026-11-09","2026-11-16","2026-11-23","2026-11-30"],"qty":[139.5,149.6,134.4,124,120.6,66.4,0,108.6,132,147.3,168.1,157.4,105.5,126.9,115.9,130.5,94.4,63.2,88.8,99.6,101.3,132.8,174.8,201,204.8,165.1,192,189.4,148.2,195.2,172.9,148,165.5,157.6,108.1,107.1,127.3,153.7,122.5,178.1,142.5,150.4,200.1,167.8,191.9,205.2,226.6,204.5,203.2,188.8,193.6,189.2,197.3,190.6,178.3,193.6,0,166.1,184.6,148,164.7,163.3,185.6,168.2,160,154.4,148,175.2,193.6,109.4,146.4,149,158.8,147.2,163.2,157.6,167.3,175.4,196,196.1,157.3,144.8,148.8,156.8,171.8,143.3,151,84.2,143.2,136.8,113.4,161.6,154.4,174.4,138.4,149.2,226.4,283.2,359.3,344.2,240.4,272.2,286.4,288,250.5,323.3,356.8,312.4,393.6,275.6,268.8,0,299.6,276,241.5,234.6,262.4,261.9,263.2,246.4,181.9,81.2,243.3,213.3,195.2,194.2,226.5,217.7,240.2,256,206.7,235.4,215.3,226.3,178.8,225.3,218.8,232.7,214.4,53.7,270.7,219.8,176.5,236,170.8,214.2,110.6,86.2,134.5,240.8,191.3,128.8,36.4],"name":"90302-K29-V801"},"bt":{"items":[{"model":"ADIDA","WAPE":48.5,"Bias":-1.9,"WAPE_1-4":47.1,"WAPE_5-9":48,"WAPE_10-13":50.5},{"model":"IMAPA","WAPE":48.5,"Bias":-1.9,"WAPE_1-4":47,"WAPE_5-9":47.9,"WAPE_10-13":50.6},{"model":"AutoTheta","WAPE":48.9,"Bias":1,"WAPE_1-4":47.6,"WAPE_5-9":47.8,"WAPE_10-13":51.8},{"model":"MA13","WAPE":49.2,"Bias":-4,"WAPE_1-4":47.7,"WAPE_5-9":49.6,"WAPE_10-13":50.4},{"model":"AutoETS","WAPE":49.3,"Bias":-0.2,"WAPE_1-4":48,"WAPE_5-9":48.4,"WAPE_10-13":51.9},{"model":"MA4","WAPE":50.2,"Bias":-2.2,"WAPE_1-4":48.1,"WAPE_5-9":49.1,"WAPE_10-13":53.6},{"model":"Naive","WAPE":60.1,"Bias":-3,"WAPE_1-4":58.7,"WAPE_5-9":57.4,"WAPE_10-13":64.9},{"model":"CrostonOptimized","WAPE":64.1,"Bias":13.7,"WAPE_1-4":62.7,"WAPE_5-9":63.2,"WAPE_10-13":66.6},{"model":"SeasonalNaive","WAPE":70.3,"Bias":-1.4,"WAPE_1-4":72.4,"WAPE_5-9":68.9,"WAPE_10-13":70}],"total":[{"model":"AutoTheta","WAPE":16.4,"Bias":-1.9,"WAPE_1-4":16.6,"WAPE_5-9":15.3,"WAPE_10-13":17.6},{"model":"AutoETS","WAPE":16.7,"Bias":-4.7,"WAPE_1-4":16.6,"WAPE_5-9":15.3,"WAPE_10-13":18.6},{"model":"ADIDA","WAPE":16.7,"Bias":-4.8,"WAPE_1-4":16.8,"WAPE_5-9":15.5,"WAPE_10-13":18.2},{"model":"IMAPA","WAPE":16.7,"Bias":-4.8,"WAPE_1-4":16.8,"WAPE_5-9":15.5,"WAPE_10-13":18.2},{"model":"MA13","WAPE":16.9,"Bias":-5.2,"WAPE_1-4":16.4,"WAPE_5-9":15.6,"WAPE_10-13":18.8},{"model":"CrostonOptimized","WAPE":17.1,"Bias":-4.3,"WAPE_1-4":17,"WAPE_5-9":15.9,"WAPE_10-13":18.7},{"model":"MA4","WAPE":19.1,"Bias":-3.6,"WAPE_1-4":19.2,"WAPE_5-9":17.8,"WAPE_10-13":20.7},{"model":"SeasonalNaive","WAPE":22.2,"Bias":-13.9,"WAPE_1-4":25.6,"WAPE_5-9":19.2,"WAPE_10-13":22.6},{"model":"Naive","WAPE":24.3,"Bias":-5.4,"WAPE_1-4":24,"WAPE_5-9":22.3,"WAPE_10-13":27.1}],"wins":{"Naive":52,"AutoETS":45,"AutoTheta":45,"MA4":39,"CrostonOptimized":32,"ADIDA":26,"MA13":24,"SeasonalNaive":24,"IMAPA":4},"cutoffs":["2025-11-24","2026-01-19","2026-03-16","2026-05-11","2026-07-06","2026-08-31"],"exTotal":{"ds":["2026-09-07","2026-09-14","2026-09-21","2026-09-28","2026-10-05","2026-10-12","2026-10-19","2026-10-26","2026-11-02","2026-11-09","2026-11-16","2026-11-23","2026-11-30"],"y":[2.581,2.57,2.971,3.711,2.965,3.058,2.978,3.659,3.351,3.474,2.874,2.588,3.206],"SeasonalNaive":[2.681,1.92,2.118,2.561,2.464,2.368,2.7,2.234,2.631,2.346,2.987,3.066,3.158],"AutoETS":[2.627,2.628,2.629,2.63,2.631,2.632,2.633,2.634,2.635,2.635,2.636,2.637,2.638],"AutoTheta":[2.598,2.603,2.607,2.612,2.617,2.621,2.626,2.631,2.635,2.64,2.645,2.65,2.654],"cutoff":"2026-08-31"}},"iv":{"hist_ds":["2026-03-09","2026-03-16","2026-03-23","2026-03-30","2026-04-06","2026-04-13","2026-04-20","2026-04-27","2026-05-04","2026-05-11","2026-05-18","2026-05-25","2026-06-01","2026-06-08","2026-06-15","2026-06-22","2026-06-29","2026-07-06","2026-07-13","2026-07-20","2026-07-27","2026-08-03","2026-08-10","2026-08-17","2026-08-24","2026-08-31"],"hist_y":[2.379,2.689,2.638,3.973,2.746,2.326,2.538,1.844,3.349,2.992,3.065,3.996,2.316,2.449,2.545,2.788,3.593,2.671,2.584,2.683,2.834,2.849,1.877,2.342,2.81,1.382],"ds":["2026-09-07","2026-09-14","2026-09-21","2026-09-28","2026-10-05","2026-10-12","2026-10-19","2026-10-26","2026-11-02","2026-11-09","2026-11-16","2026-11-23","2026-11-30"],"p50":[2.598,2.603,2.607,2.612,2.617,2.621,2.626,2.631,2.635,2.64,2.645,2.65,2.654],"lo":[1.894,1.943,1.876,1.851,1.946,1.925,1.828,1.877,1.781,1.84,1.889,1.85,1.91],"hi":[3.325,3.246,3.308,3.335,3.139,3.274,3.456,3.372,3.292,3.376,3.445,3.399,3.364],"y":[2.581,2.57,2.971,3.711,2.965,3.058,2.978,3.659,3.351,3.474,2.874,2.588,3.206],"coverage":9}};

DATA.cols = [
  [0, "delivery_date", "thoi-gian", "Ngày giao theo kế hoạch. 02/01/2024 → 01/04/2027, 953 ngày khác nhau.", "Trục thời gian của chuỗi. Gộp về tuần bắt đầu thứ 2."],
  [1, "customer_id", "khoa", "203961, 2616681…", "Khoá sang DimCustomer cột 0."],
  [2, "customer_code", "khoa", "KH00207, KH00002…", "309 khách."],
  [3, "customer_name", "mo-ta", "CÔNG TY HONDA VIỆT NAM…", "Dùng để tách chuỗi theo khách lớn."],
  [4, "item_id", "khoa", "607521…", "Khoá sang DimItem cột 0, khớp 100%."],
  [5, "item_code", "khoa", "1.4.02.0012…", "2.340 mã. Là unique_id của chuỗi."],
  [6, "item_name", "mo-ta", "Vòng cách phuốc dưới…", "Tên mã hàng, thường kèm mã linh kiện của khách."],
  [7, "❓ mã model", "can-hoi", "06AF, 06DCC (27% trống)", "Có thể là mã model xe của khách. Nếu đúng thì nhóm mã theo model được."],
  [8, "❓ mã phụ", "can-hoi", "9204, V2AF06 (20% trống)", "Chưa rõ ý nghĩa."],
  [9, "❓ luôn = 0", "can-hoi", "0", "Có thể là số lượng đã giao chưa được điền."],
  [10, "quantity", "muc-tieu", "Trung vị 600, lớn nhất 380.000", "Biến mục tiêu tạm thời."],
  [11, "unit_price", "mo-ta", "Trung vị 7.561", "Feature giá; dùng tính giá trị thiếu hụt."],
  [12, "amount", "mo-ta", "= quantity × unit_price", "Đúng ở 99,99% số dòng."],
  [13, "so_number", "khoa", "10514233SO… (9.348 đơn)", "Số đơn bán. Một ngày có thể có nhiều đơn."],
  [14, "❓ customer_po", "can-hoi", "86% trống", "Có thể là số PO của khách."],
  [15, "(gần như trống)", "bo", "", "Bỏ."],
  [16, "(trống)", "bo", "", "Bỏ."],
  [17, "❓ khu vực", "can-hoi", "VP 128.319 · HN 35.661 · OTO 375 · trống 56.030", "Có thể là khu vực hoặc bộ phận bán."],
  [18, "snapshot_ts", "bo", "2026-12-08 16:00", "Thời điểm export."],
];
DATA.need = [
  ["1", "cao", "Phiếu xuất kho thực tế", "FactInventoryIssue", "Biến mục tiêu thật; đo KHGH lệch thực tế bao nhiêu.", "Ngày, mã, kho, khách, số lượng, loại chứng từ (HD = xuất bán)."],
  ["2", "cao", "Lịch sử phiên bản KHGH", "FactDeliveryPlan (bản lưu)", "Backtest không nhìn trộm; dùng KHGH làm feature.", "Mỗi lần khách gửi/sửa: ngày tạo, ngày sửa, phiên bản, số lượng."],
  ["3", "cao", "Header + nghĩa các cột", "IT Bravo", "Tránh đọc sai cột.", "Tên cột cho cả 3 file; nghĩa cột 7, 8, 9, 14, 17."],
  ["4", "vua", "Tồn kho & nhập kho", "FactInventoryReceipt, FactOpenInventory, DimWarehouse", "Mô phỏng thiếu hàng ↔ tồn kho ở Giai đoạn 6.", "Tồn đầu năm, phiếu nhập, danh mục kho."],
  ["5", "vua", "Định mức & phân loại", "DimMinStock, DimInventoryCategory, FactInventoryLevel", "So với cách tính định mức hiện tại; phân nhóm ABC/XYZ/FSN.", "AsOfDate, DemandQty_30/60/90, RequiredQty, ABC, XYZ, FSN, mức tối đa."],
  ["6", "thap", "BOM & đơn mua", "BOM, FactPurchase", "Giai đoạn mở rộng: từ dự báo thành phẩm ra nhu cầu vật tư.", "Định mức vật tư mỗi thành phẩm, lead time nhà cung cấp."],
  ["7", "tu-lam", "Lịch Việt Nam & lịch khách", "Nhóm tự lập", "Feature Tết, lễ, ngày làm bù.", "Tết: 10/02/2024, 29/01/2025, 17/02/2026, 06/02/2027; lịch nghỉ của Honda, Yamaha nếu có."],
];
DATA.tracks = [
  ["A", "thong-ke", "AutoETS, AutoTheta, AutoARIMA, MSTL", "statsforecast", "Nên dùng", "Mở rộng từ auto_forecast_demo.py sang dữ liệu tuần. Chạy CPU, vài chục giây cho 300 mã. AutoTheta đứng đầu chuỗi tổng (16,4%)."],
  ["B", "thong-ke", "ADIDA, IMAPA, TSB, Croston", "statsforecast", "Nên dùng", "Cho nhóm gián đoạn và cục (1.128 mã, 45,9% sản lượng). ADIDA/IMAPA đứng đầu ở cấp mã trong lần chạy thử (48,5%)."],
  ["C", "nen", "timesfm-3, chronos-2", "timesfm, chronos-forecasting", "Cân nhắc", "Hai mô hình nền tốt nhất ở BT-01. Cần GPU. Hữu ích cho mã có lịch sử ngắn. Thử độ dài context 512 và 1024."],
  ["D", "ml", "LightGBM / CatBoost toàn cục", "mlforecast", "Nên dùng", "Giả thuyết chính: thêm KHGH đã biết cho các tuần tới, lịch Tết, nhóm hàng, khách hàng, giá. BT-01 chỉ thử GBDT không có biến ngoại sinh."],
  ["E", "ml", "AutoGluon-TimeSeries", "autogluon", "Cân nhắc", "Mốc đối chứng 'một lệnh fit()': nếu các track tự làm không thắng được thì dùng luôn AutoGluon."],
  ["F", "phan-cap", "Bottom-up, MinT", "hierarchicalforecast", "Nên dùng", "Đối chiếu mã → nhóm → tổng. Cấp tổng sai 16% so với 49% ở cấp mã, nên đối chiếu giúp giữ tổng đúng."],
];
DATA.phases = [
  ["G1", "1–2", "Thu thập dữ liệu, hợp đồng dữ liệu, load.py, validate.py", "Có biến mục tiêu được thống nhất", "Gửi yêu cầu dữ liệu · lập lịch Tết/lễ · đọc CSV có tên cột · kiểm tra schema, khoá, số âm, trùng · lưu parquet vào data/processed/."],
  ["G2", "2–3", "EDA, phân nhóm ADI/CV², so KHGH với thực xuất", "Chốt phạm vi mã và danh sách nhóm", "Gộp theo tuần ở 4 cấp · xu hướng, mùa vụ, Tết · reports/tables/series_segments.csv · báo cáo EDA ngắn."],
  ["G3", "3–4", "Khung backtest, các mốc so sánh, bảng leaderboard", "Chạy lại bằng một lệnh ra cùng kết quả", "Walk-forward ≥ 8 lần cắt, h = 13 · WAPE, Bias, MASE, RMSE, pinball · mốc Naive, SeasonalNaive, MA, KHGH-as-forecast."],
  ["G4", "4–8", "Track A–F chạy song song", "Có track thắng mốc KHGH trên 300 mã chính ở tầm 5–13 tuần", "Mỗi lần chạy có config YAML · ablation feature cho Track D · leaderboard round 1."],
  ["G5", "8–9", "Chọn mô hình theo nhóm, ghép, đối chiếu phân cấp", "Thắng trên đoạn giữ riêng 13 tuần cuối", "Ghép top 2–3 chỉ khi tốt hơn mô hình đơn · docs/model_card.md."],
  ["G6", "9–10", "Hiệu chỉnh khoảng tin cậy, tính tồn an toàn", "Có bảng so sánh thiếu hàng ↔ tồn kho", "Conformal prediction trên phần dư backtest · mô phỏng ngược 2025–2026."],
  ["G7", "10–12", "FactForecast, pipeline hằng tuần, trang dashboard", "Bản demo trên Power BI", "src/pipeline/run_weekly.py · DemandQty_N = max(KHGH, P50) · trang Dự báo vs KHGH vs Thực xuất."],
  ["G8", "12+", "Chạy tự động, giám sát, mở rộng sang vật tư", "Chạy ổn 4 tuần liền", "Cảnh báo khi WAPE tăng > 30% so với backtest · lưu phiên bản mô hình · BOM cho vật tư."],
];

const GLOSS = [
  ["co", "Time series", "Chuỗi thời gian", "Dãy số đo theo thời gian đều nhau, ví dụ sản lượng mỗi tuần."],
  ["co", "KHGH", "Kế hoạch giao hàng", "Lịch khách báo trước: ngày nào cần bao nhiêu sản phẩm (bảng DeliveryPlan)."],
  ["co", "Horizon", "Tầm dự báo", "Dự báo xa bao nhiêu bước; ở đây 13 tuần."],
  ["co", "unique_id", "Mã chuỗi", "Tên của một chuỗi, ví dụ một mã hàng; cùng với ds (thời điểm) và y (giá trị) tạo thành định dạng chuẩn."],
  ["co", "Baseline", "Mốc so sánh", "Mô hình rất đơn giản; mô hình mới phải thắng nó mới có giá trị."],
  ["co", "SKU", "Stock Keeping Unit", "Một mã hàng trong kho."],
  ["du-lieu", "BravoDW", "Kho dữ liệu Bravo", "Cơ sở dữ liệu SQL Server mà dashboard FOMECO lấy số."],
  ["du-lieu", "Snapshot", "Bản chụp", "Trạng thái dữ liệu tại một thời điểm; KHGH hiện có là bản chụp 08/12/2026."],
  ["du-lieu", "Data leakage", "Rò rỉ dữ liệu", "Mô hình vô tình được dùng thông tin chưa có tại thời điểm dự báo, làm kết quả đẹp giả."],
  ["du-lieu", "Feature", "Biến đầu vào", "Thông tin đưa vào mô hình ngoài lịch sử chuỗi, ví dụ tuần Tết, KHGH đã biết."],
  ["du-lieu", "Exogenous", "Biến ngoại sinh", "Biến đến từ bên ngoài chuỗi đang dự báo, ví dụ lịch lễ, kế hoạch của khách."],
  ["du-lieu", "ADI", "Average Demand Interval", "Trung bình bao nhiêu tuần mới có một tuần giao hàng; lớn hơn 1,32 là gián đoạn."],
  ["du-lieu", "CV²", "Bình phương hệ số biến thiên", "Đo lượng mỗi lần giao khác nhau nhiều hay ít; lớn hơn 0,49 là biến động."],
  ["du-lieu", "Intermittent", "Nhu cầu gián đoạn", "Chuỗi có nhiều tuần bằng 0 xen giữa các tuần có giao hàng."],
  ["du-lieu", "Pareto", "Nguyên tắc 80/20", "Phần nhỏ số mã chiếm phần lớn sản lượng."],
  ["mo-hinh", "Naive", "Mô hình ngây thơ", "Dự báo tuần tới bằng đúng tuần vừa rồi."],
  ["mo-hinh", "SeasonalNaive", "Lặp lại mùa trước", "Dự báo bằng cùng tuần năm trước."],
  ["mo-hinh", "AutoETS", "Exponential smoothing tự động", "Làm trơn mũ, tự chọn dạng xu hướng và mùa vụ."],
  ["mo-hinh", "AutoTheta", "Phương pháp Theta tự động", "Tách xu hướng dài hạn và biến động ngắn hạn rồi ghép lại."],
  ["mo-hinh", "AutoARIMA", "ARIMA tự chọn bậc", "Mô hình tự hồi quy, tự chọn bậc (p, d, q)."],
  ["mo-hinh", "Croston", "Phương pháp Croston", "Dự báo riêng lượng mỗi lần giao và khoảng cách giữa các lần giao."],
  ["mo-hinh", "ADIDA", "Gộp rồi tách", "Gộp chuỗi thưa thành khối lớn hơn để dự báo, rồi chia lại."],
  ["mo-hinh", "IMAPA", "ADIDA nhiều mức gộp", "Làm ADIDA ở nhiều mức gộp rồi lấy trung bình."],
  ["mo-hinh", "TSB", "Teunter–Syntetos–Babai", "Biến thể Croston, cập nhật xác suất có giao hàng mỗi kỳ, xử lý tốt mã sắp ngừng."],
  ["mo-hinh", "LightGBM", "Gradient boosting", "Mô hình cây học từ bảng feature; dùng một mô hình cho mọi mã."],
  ["mo-hinh", "Foundation model", "Mô hình nền", "Mô hình đã huấn luyện sẵn trên rất nhiều chuỗi, dự báo được ngay không cần huấn luyện lại."],
  ["mo-hinh", "Zero-shot", "Không cần huấn luyện", "Dùng mô hình nền dự báo trực tiếp trên dữ liệu mới."],
  ["mo-hinh", "Ensemble", "Ghép mô hình", "Lấy trung bình dự báo của vài mô hình tốt."],
  ["mo-hinh", "Reconciliation", "Đối chiếu phân cấp", "Chỉnh dự báo các cấp (mã, nhóm, tổng) sao cho cộng lại khớp nhau."],
  ["do", "Backtest", "Kiểm tra trên quá khứ", "Giả vờ đứng ở một ngày trong quá khứ, dự báo, rồi so với thực tế."],
  ["do", "Cutoff", "Ngày cắt / ngày chốt", "Mốc thời gian mà mô hình chỉ được thấy dữ liệu trước đó."],
  ["do", "WAPE", "Weighted Absolute Percentage Error", "Tổng sai số tuyệt đối chia tổng thực tế; chỉ số chính."],
  ["do", "Bias", "Độ lệch", "Dự báo cao hay thấp có hệ thống so với thực tế."],
  ["do", "MASE", "Mean Absolute Scaled Error", "Sai số chia cho sai số của Naive; nhỏ hơn 1 là tốt hơn Naive."],
  ["do", "RMSE", "Root Mean Squared Error", "Căn trung bình bình phương sai số; phạt nặng sai số lớn."],
  ["do", "Pinball loss", "Hàm mất mát quantile", "Đo chất lượng của một mức quantile như P90."],
  ["do", "Quantile", "Phân vị", "P90 là mức mà 90% khả năng thực tế thấp hơn."],
  ["do", "Coverage", "Độ phủ", "Tỷ lệ giá trị thật nằm trong khoảng dự báo."],
  ["do", "Conformal prediction", "Hiệu chỉnh khoảng", "Nới hoặc thu khoảng dự báo dựa trên sai số backtest để độ phủ đúng mức."],
  ["do", "Safety stock", "Tồn an toàn", "Lượng trữ thêm để không thiếu hàng khi nhu cầu cao hơn dự báo."],
  ["do", "Lead time", "Thời gian chờ", "Từ lúc đặt sản xuất hoặc mua đến lúc có hàng."],
];
const GROUPS = [["all", "Tất cả"], ["co", "Cơ bản"], ["du-lieu", "Dữ liệu"], ["mo-hinh", "Mô hình"], ["do", "Đo lường"]];

const vn = s => s.split("-").reverse().slice(0, 2).join("/");
const barH = (R, id, board, best) => R.mk(id, {type: "bar",
  data: {labels: board.map(r => r.model), datasets: [{data: board.map(r => r.WAPE), backgroundColor: board.map((r, i) => i === 0 ? R.C.teal : R.C.soft), borderRadius: 6}]},
  options: {indexAxis: "y", plugins: {legend: {display: false}, tooltip: {callbacks: {label: c => "WAPE " + R.fmt(c.raw, 1) + "% · Bias " + R.fmt(board[c.dataIndex].Bias, 1) + "%"}}},
    scales: {x: {beginAtZero: true, ticks: {callback: v => v + "%"}}, y: {grid: {display: false}}}}});

const BUILD = {
  front(R) {
    const v = DATA.vis;
    R.mk("chFront", {type: "bar", data: {labels: v.labels.map(vn), datasets: [{data: v.pct, backgroundColor: v.pct.map(p => p > 50 ? R.C.blue : R.C.amber), borderRadius: 6}]},
      options: {plugins: {legend: {display: false}, tooltip: {callbacks: {label: c => R.fmt(c.raw, 1) + "% so với tuần trung bình"}}}, scales: {x: {grid: {display: false}}, y: {beginAtZero: true, max: 110, ticks: {callback: v => v + "%"}}}}});
  },
  "bai-toan"(R) {
    const v = DATA.vis;
    R.mk("chVis", {type: "bar", data: {labels: v.labels.map(vn), datasets: [
      {type: "line", label: "Trung bình tuần 2026", data: v.labels.map(() => v.avg2026), borderColor: R.C.ink, borderDash: [6, 4], pointRadius: 0},
      {label: "KHGH đã biết (triệu)", data: v.qty, backgroundColor: v.pct.map(p => p > 50 ? R.C.blue : R.C.amber), borderRadius: 6}]},
      options: {scales: {x: {grid: {display: false}}, y: {beginAtZero: true, ticks: {callback: v => R.fmt(v, 1)}}}}});
  },
  "du-lieu"(R) {
    const m = DATA.monthly;
    R.mk("chMonthly", {type: "bar", data: {labels: m.labels.map(l => l.slice(5) + "/" + l.slice(2, 4)), datasets: [{data: m.qty, backgroundColor: m.labels.map(l => l >= "2027" ? R.C.soft : R.C.blue), borderRadius: 4}]},
      options: {plugins: {legend: {display: false}, tooltip: {callbacks: {label: c => R.fmt(c.raw, 2) + " triệu"}}}, scales: {x: {grid: {display: false}}, y: {beginAtZero: true}}}});
    const c = DATA.cust;
    R.mk("chCust", {type: "doughnut", data: {labels: c.labels, datasets: [{data: c.share, backgroundColor: [R.C.amber, R.C.blue, R.C.teal, R.C.violet, R.C.red, R.C.good, R.C.soft]}]},
      options: {plugins: {legend: {position: "right"}, tooltip: {callbacks: {label: x => x.label + ": " + R.fmt(x.raw, 1) + "%"}}}}});
    R.mk("chDow", {type: "bar", data: {labels: ["T2", "T3", "T4", "T5", "T6", "T7", "CN"], datasets: [{data: DATA.dow, backgroundColor: DATA.dow.map((d, i) => i < 5 ? R.C.blue : R.C.amber), borderRadius: 6}]},
      options: {plugins: {legend: {display: false}}, scales: {x: {grid: {display: false}}, y: {beginAtZero: true, ticks: {callback: v => R.fmt(v)}}}}});
    const tb = R.$id("tCols").querySelector("tbody");
    const lab = {"thoi-gian": "Thời gian", khoa: "Khoá", "mo-ta": "Mô tả", "muc-tieu": "Mục tiêu", "can-hoi": "Cần hỏi", bo: "Bỏ"};
    R.chips("fCols", [["all", "Tất cả"], ["muc-tieu", "Mục tiêu"], ["khoa", "Khoá"], ["can-hoi", "Cần hỏi ❓"], ["bo", "Bỏ"]], k => {
      tb.innerHTML = DATA.cols.map((r, i) => [r, i]).filter(([r]) => k === "all" || r[2] === k)
        .map(([r, i]) => '<tr class="row" data-i="' + i + '"><td>' + r[0] + '</td><td><code>' + r[1] + '</code></td><td>' + lab[r[2]] + '</td><td>' + r[3] + '</td></tr>').join("");
    });
    R.expandRows(tb, tr => DATA.cols[+tr.dataset.i][4], 4);
  },
  "dac-diem"(R) {
    const p = DATA.pareto;
    R.mk("chPareto", {type: "line", data: {labels: p.n.map(n => R.fmt(n)), datasets: [{data: p.share, borderColor: R.C.blue, backgroundColor: R.C.band(.15), fill: true, pointRadius: 3, tension: .2}]},
      options: {plugins: {legend: {display: false}, tooltip: {callbacks: {title: t => "Top " + t[0].label + " mã", label: c => R.fmt(c.raw, 1) + "% sản lượng"}}}, scales: {x: {title: {display: true, text: "số mã lớn nhất"}, grid: {display: false}}, y: {beginAtZero: true, max: 100, ticks: {callback: v => v + "%"}}}}});
    const d = DATA.days;
    R.mk("chDays", {type: "bar", data: {labels: d.labels, datasets: [{data: d.n, backgroundColor: d.labels.map((l, i) => i >= 4 ? R.C.teal : R.C.soft), borderRadius: 6}]},
      options: {plugins: {legend: {display: false}}, scales: {x: {title: {display: true, text: "số ngày có giao hàng"}, grid: {display: false}}, y: {beginAtZero: true}}}});
    const s = DATA.seg, nm = {smooth: "Đều", erratic: "Biến động", intermittent: "Gián đoạn", lumpy: "Cục", short: "Quá ngắn / mới"};
    R.mk("chSeg", {type: "bar", data: {labels: s.cls.map(c => nm[c]), datasets: [
      {label: "Số mã", data: s.n, backgroundColor: R.C.blue, borderRadius: 6, yAxisID: "y"},
      {label: "% sản lượng", data: s.qty_share, backgroundColor: R.C.amber, borderRadius: 6, yAxisID: "y1"}]},
      options: {scales: {x: {grid: {display: false}}, y: {beginAtZero: true, title: {display: true, text: "số mã"}}, y1: {beginAtZero: true, position: "right", max: 100, grid: {display: false}, ticks: {callback: v => v + "%"}}}}});
    const cond = {smooth: "ADI < 1,32 · CV² < 0,49", erratic: "ADI < 1,32 · CV² ≥ 0,49", intermittent: "ADI ≥ 1,32 · CV² < 0,49", lumpy: "ADI ≥ 1,32 · CV² ≥ 0,49", short: "< 13 tuần hoặc < 3 tuần có giao"};
    const mdl = {smooth: "AutoETS, AutoTheta, mô hình nền, LightGBM", erratic: "Như trên, ưu tiên dự báo xác suất", intermittent: "ADIDA, IMAPA, TSB, Croston", lumpy: "TSB, chronos-2, hoặc dự báo cấp nhóm", short: "Dự báo cấp nhóm rồi chia; mô hình nền"};
    R.$id("tSeg").innerHTML = s.cls.map((c, i) => "<tr><td><b>" + nm[c] + "</b></td><td>" + cond[c] + '</td><td class="r">' + R.fmt(s.n[i]) + '</td><td class="r">' + R.fmt(s.qty_share[i], 1) + "%</td><td>" + mdl[c] + "</td></tr>").join("");
    const t = DATA.tet;
    R.mk("chTet", {type: "line", data: {labels: t.labels.map(l => "tuần " + l), datasets: [
      {label: "Tết 2025 (29/01)", data: t["2025"], borderColor: R.C.blue, pointRadius: 4, tension: .1},
      {label: "Tết 2026 (17/02)", data: t["2026"], borderColor: R.C.amber, pointRadius: 4, tension: .1}]},
      options: {scales: {x: {grid: {display: false}}, y: {beginAtZero: true, ticks: {callback: v => v + "%"}}}}});
    const e = DATA.example;
    R.mk("chExample", {type: "line", data: {labels: e.labels.map(R.shortDate), datasets: [{data: e.qty, borderColor: R.C.teal, pointRadius: 0, borderWidth: 1.5, tension: 0}]},
      options: {plugins: {legend: {display: false}, tooltip: {callbacks: {label: c => R.fmt(c.raw, 1) + " nghìn"}}}, scales: {x: {grid: {display: false}, ticks: {maxTicksLimit: 12}}, y: {beginAtZero: true, title: {display: true, text: "nghìn sản phẩm/tuần"}}}}});
    const nz = e.qty.filter(v => v > 0).length;
    R.$id("capExample").textContent = "Mã " + e.name + ", tuần 01/2024 → 30/11/2026, nghìn sản phẩm/tuần. " + nz + "/" + e.qty.length + " tuần có giao hàng. Kể cả mã lớn nhất cũng dao động mạnh từ tuần này sang tuần khác, và các tuần Tết về 0.";
  },
  "can-them"(R) {
    const tb = R.$id("tNeed").querySelector("tbody");
    const lv = {cao: '<span class="pill fit-bad">Cao</span>', vua: '<span class="pill fit-mid">Vừa</span>', thap: '<span class="pill fam-fw">Thấp</span>', "tu-lam": '<span class="pill fit-good">Tự làm</span>'};
    R.chips("fNeed", [["all", "Tất cả"], ["cao", "Ưu tiên cao"], ["vua", "Vừa"], ["thap", "Thấp"], ["tu-lam", "Nhóm tự làm"]], k => {
      tb.innerHTML = DATA.need.map((r, i) => [r, i]).filter(([r]) => k === "all" || r[1] === k)
        .map(([r, i]) => '<tr class="row" data-i="' + i + '"><td>' + r[0] + " " + lv[r[1]] + "</td><td><b>" + r[2] + "</b></td><td><code>" + r[3] + "</code></td><td>" + r[4] + "</td></tr>").join("");
    });
    R.expandRows(tb, tr => "<b>Trường cần có:</b> " + DATA.need[+tr.dataset.i][5], 4);
  },
  "chon-model"(R) {
    const tb = R.$id("tTrack").querySelector("tbody");
    const fit = {"Nên dùng": "fit-good", "Cân nhắc": "fit-mid"};
    R.chips("fTrack", [["all", "Tất cả"], ["thong-ke", "Thống kê"], ["nen", "Mô hình nền"], ["ml", "ML"], ["phan-cap", "Phân cấp"]], k => {
      tb.innerHTML = DATA.tracks.map((r, i) => [r, i]).filter(([r]) => k === "all" || r[1] === k)
        .map(([r, i]) => '<tr class="row" data-i="' + i + '"><td><b>' + r[0] + "</b></td><td>" + r[2] + "</td><td><code>" + r[3] + '</code></td><td><span class="pill ' + fit[r[4]] + '">' + r[4] + "</span></td></tr>").join("");
    });
    R.expandRows(tb, tr => DATA.tracks[+tr.dataset.i][5], 4);
  },
  "do-luong"(R) {
    const iv = DATA.iv, y = iv.y, p = iv.p50;
    const upd = () => {
      const k = +R.$id("slBias").value / 100; let e = 0, b = 0, s = 0;
      y.forEach((v, i) => { e += Math.abs(v - p[i] * k); b += p[i] * k - v; s += v; });
      const w = e / s * 100;
      R.$id("outK").textContent = Math.round(k * 100) + "%";
      R.$id("outW").textContent = R.fmt(w, 1) + "%";
      R.$id("outB").textContent = (b >= 0 ? "+" : "") + R.fmt(b / s * 100, 1) + "%";
      R.$id("mW").style.width = Math.min(100, w * 3) + "%";
    };
    R.$id("slBias").addEventListener("input", upd); upd();
    const cuts = DATA.bt.cutoffs;
    R.mk("chCV", {type: "bar", data: {labels: cuts.map(c => "Cắt " + c.split("-").reverse().join("/")), datasets: [
      {label: "Huấn luyện (tuần)", data: cuts.map(c => Math.round((new Date(c) - new Date("2024-01-01")) / 6048e5)), backgroundColor: R.C.blue},
      {label: "Dự báo & chấm điểm (13 tuần)", data: cuts.map(() => 13), backgroundColor: R.C.amber}]},
      options: {indexAxis: "y", scales: {x: {stacked: true, title: {display: true, text: "tuần kể từ 01/01/2024"}}, y: {stacked: true, grid: {display: false}}}}});
  },
  "chay-thu"(R) {
    barH(R, "chBoardItems", DATA.bt.items);
    barH(R, "chBoardTotal", DATA.bt.total);
    const tb = R.$id("tBoard").querySelector("tbody");
    R.chips("fLevel", [["items", "291 mã chính"], ["total", "Tổng công ty"]], k => {
      tb.innerHTML = DATA.bt[k].map((r, i) => "<tr" + (i === 0 ? ' style="background:var(--good-bg)"' : "") + "><td>" + r.model + '</td><td class="r"><b>' + R.fmt(r.WAPE, 1) + '%</b></td><td class="r">' + R.fmt(r.Bias, 1) + '%</td><td class="r">' + R.fmt(r["WAPE_1-4"], 1) + '%</td><td class="r">' + R.fmt(r["WAPE_5-9"], 1) + '%</td><td class="r">' + R.fmt(r["WAPE_10-13"], 1) + "%</td></tr>").join("");
    }, "items");
    const w = Object.entries(DATA.bt.wins).sort((a, b) => b[1] - a[1]);
    R.mk("chWins", {type: "bar", data: {labels: w.map(x => x[0]), datasets: [{data: w.map(x => x[1]), backgroundColor: R.C.violet, borderRadius: 6}]},
      options: {plugins: {legend: {display: false}}, scales: {x: {grid: {display: false}}, y: {beginAtZero: true, title: {display: true, text: "số mã thắng"}}}}});
    const ex = DATA.bt.exTotal;
    R.mk("chExTotal", {type: "line", data: {labels: ex.ds.map(R.shortDate), datasets: [
      {label: "Thực tế", data: ex.y, borderColor: R.C.ink, pointRadius: 3},
      {label: "AutoTheta", data: ex.AutoTheta, borderColor: R.C.teal, pointRadius: 0},
      {label: "SeasonalNaive", data: ex.SeasonalNaive, borderColor: R.C.amber, borderDash: [5, 4], pointRadius: 0}]},
      options: {scales: {x: {grid: {display: false}}, y: {beginAtZero: true}}}});
  },
  "dau-ra"(R) {
    const iv = DATA.iv, n = iv.hist_ds.length, labels = iv.hist_ds.concat(iv.ds).map(R.shortDate);
    const pad = a => Array(n).fill(null).concat(a);
    R.mk("chBand", {type: "line", data: {labels, datasets: [
      {label: "_hi", data: pad(iv.hi), borderColor: "transparent", backgroundColor: R.C.band(.2), fill: "+1", pointRadius: 0},
      {label: "_lo", data: pad(iv.lo), borderColor: "transparent", pointRadius: 0},
      {label: "Lịch sử", data: iv.hist_y.concat(Array(iv.ds.length).fill(null)), borderColor: R.C.ink, pointRadius: 0},
      {label: "P50 dự báo", data: pad(iv.p50), borderColor: R.C.blue, pointRadius: 0, borderWidth: 2},
      {label: "Thực tế (chưa cho mô hình thấy)", data: pad(iv.y), borderColor: R.C.amber, pointRadius: 3, borderDash: [4, 3]}]},
      options: {plugins: {legend: {labels: {filter: i => !i.text.startsWith("_")}}}, scales: {x: {grid: {display: false}, ticks: {maxTicksLimit: 14}}, y: {beginAtZero: true, title: {display: true, text: "triệu sản phẩm/tuần"}}}}});
  },
  "lo-trinh"(R) {
    const tb = R.$id("tPhase").querySelector("tbody");
    tb.innerHTML = DATA.phases.map((r, i) => '<tr class="row" data-i="' + i + '"><td><b>' + r[0] + "</b></td><td>" + r[1] + "</td><td>" + r[2] + "</td><td>" + r[3] + "</td></tr>").join("");
    R.expandRows(tb, tr => "<b>Việc cần làm:</b> " + DATA.phases[+tr.dataset.i][4], 4);
  },
};
