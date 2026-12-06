# 06. Phỏng vấn, CV và hướng mở rộng

## Ghi vào CV (chỉnh theo thực tế bạn đã làm lại và hiểu)

**E-commerce Analytics (SQL, DuckDB, Python)** | github.com/<ten-ban>/ecommerce-analytics-sql
- Xây quy trình phân tích trên dữ liệu bán hàng mô phỏng (12.000 khách, 24.600 đơn, 24 tháng) bằng SQL
  (DuckDB): làm sạch (CTE, ROW_NUMBER), mô hình staging -> fact/dim với grain rõ ràng, 6 câu hỏi kinh doanh.
- Tính KPI (doanh thu, AOV, biên lợi nhuận, MoM), cohort retention theo kênh và phân khúc RFM; phát hiện
  Electronics chiếm 64,5% doanh thu nhưng biên chỉ 11,4%, khách kênh ads giữ chân thấp nhất (6,7% sau 6 tháng).
- Phân tích A/B test (kiểm tra SRM, z-test, khoảng tin cậy, cỡ mẫu): chỉ ra chênh lệch conversion có ý nghĩa
  thống kê nhưng thí nghiệm chưa đủ power cho hiệu ứng 1,5 điểm phần trăm.
- Viết 35 test (làm sạch, đối soát doanh thu, tính tái lập) và CI bằng GitHub Actions.

Luôn ghi rõ "dữ liệu mô phỏng". Đừng viết "tăng doanh thu X%" vì không có tác động kinh doanh thật.

## Chuỗi commit gợi ý (đưa lên GitHub từng bước)
1. `add project structure and config`
2. `add data generator with planted patterns`
3. `add staging queries`
4. `add marts with order and line grain`
5. `add monthly and category KPIs`
6. `add cohort retention`
7. `add RFM segments`
8. `add AB test analysis`
9. `add report and charts`
10. `add tests` / `add CI workflow` / `write README`

## Hướng mở rộng (làm thêm nếu có thời gian, đáng giá hơn việc thêm công nghệ)
- **Power BI / Tableau**: nhiều JD DA yêu cầu. Import `reports/tables/*.csv`, dựng 3 trang: Tổng quan, Bán hàng,
  Khách hàng. Chụp ảnh đưa vào README. Project này cố ý không có dashboard Streamlit để bạn làm bước này bằng
  công cụ BI thật.
- Thay dữ liệu mô phỏng bằng dữ liệu thật (Olist trên Kaggle), giữ nguyên cách làm.
- Thêm bảng chi phí marketing để tính CAC và so sánh ROI giữa các kênh.

## 10 câu hỏi tự kiểm tra trước khi phỏng vấn
1. Grain của `fct_orders` và `fct_order_lines` là gì? Sai grain gây lỗi gì?
2. Vì sao revenue chỉ tính đơn `completed`?
3. `LAG` làm gì? Tháng đầu tiên cho giá trị gì?
4. Vì sao retention chỉ tính các ô đã xảy ra?
5. Vì sao RFM dùng CASE cho R và F?
6. Snapshot date của RFM là gì, tại sao cố định?
7. SRM là gì?
8. Tại sao loại user chưa đủ 14 ngày?
9. p = 0,031 và khoảng tin cậy +0,12 đến +2,39 điểm phần trăm nói gì?
10. Giới hạn lớn nhất của project này là gì? (Dữ liệu mô phỏng, chưa có chi phí marketing.)
