# 03. KPI, cohort retention, RFM

## KPI (`sql/03_kpis.sql`)
Công thức nằm trong `docs/metric_definitions.md`. Điểm cần nhớ:
- AOV = doanh thu thuần / số đơn **completed**.
- Gross margin = lợi nhuận gộp / doanh thu thuần.
- Tăng trưởng tháng (MoM) dùng `LAG`: lấy giá trị của tháng trước nằm cạnh trong kết quả đã sắp xếp.
- Doanh thu toàn bộ tăng chủ yếu vì số khách tăng, nên để thấy *mùa vụ* phải dùng "số đơn trên mỗi
  khách đang hoạt động" thay vì tổng doanh thu. Đây là kiểu suy nghĩ phân tích: tách hai nguyên nhân.
- Tỷ lệ hủy tính trên **tất cả** đơn của phương thức thanh toán đó (mẫu số khác với doanh thu).

## Cohort retention (`sql/04_cohort.sql`)
- Cohort = tháng của đơn completed đầu tiên của khách.
- `month_index` = số tháng kể từ tháng đó. Retention tháng k = % khách của cohort có đơn trong tháng k.
- Tháng 0 luôn = 100% (có test).
- **Bẫy quan trọng (right-censoring):** cohort tháng 11/2025 chưa thể có dữ liệu cho tháng 6. Nếu tính
  nó là "0% quay lại" thì kết quả bị kéo thấp một cách giả tạo. Vì vậy ta dựng sẵn "lưới" các ô đã xảy ra
  rồi mới LEFT JOIN hoạt động vào. Ô nào đã xảy ra mà không có khách thì mới là 0%.

## RFM (`sql/05_rfm.sql`)
- R (recency): bao nhiêu ngày kể từ lần mua cuối. **Càng nhỏ càng tốt.**
- F (frequency): số đơn. Càng lớn càng tốt.
- M (monetary): tổng tiền. Càng lớn càng tốt.
- Phải cố định **ngày snapshot** (ngày sau đơn cuối cùng trong dữ liệu), nếu không kết quả đổi mỗi lần chạy.
- R và F dùng `CASE WHEN` với ngưỡng cố định, vì rất nhiều khách có cùng giá trị (ví dụ F = 1). `NTILE(5)`
  sẽ cắt những khách *giống hệt nhau* vào các nhóm điểm khác nhau, vô nghĩa. M gần như liên tục nên dùng `NTILE`.
- Segment gán theo R và F. Thứ tự các `WHEN` quan trọng: dòng nào khớp trước thì thắng.

## Câu hỏi phỏng vấn có thể gặp
- *Retention khác churn thế nào?* Retention là % còn hoạt động, churn là phần bù. Cần định nghĩa "hoạt động".
- *Tại sao không dùng NTILE cho frequency?* Xem trên.
- *Kết quả RFM cho nhóm Hibernating (38% khách) bạn đề xuất gì?* Chiến dịch win-back, nhưng nên A/B test trước
  vì chưa biết họ có phản hồi không. Kết quả chỉ nói họ *từng* mua.
- *Làm sao biết kênh ads kém?* Retention và doanh thu/khách thấp hơn. Nhưng chưa có chi phí marketing nên chưa
  kết luận được ads có đáng tiền không (nêu rõ giới hạn).

## Lỗi dễ mắc
- Tính retention cho tháng chưa xảy ra.
- Gán R điểm cao cho số ngày lớn (ngược chiều).
- Dùng ngày hôm nay (`CURRENT_DATE`) làm snapshot: kết quả đổi theo ngày chạy.
