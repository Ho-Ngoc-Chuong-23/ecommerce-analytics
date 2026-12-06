# 04. A/B test (`src/ab_test.py`)

## Thứ tự làm (đúng thứ tự này, không đảo)
1. **Kiểm tra gán nhóm**: mỗi user chỉ ở một nhóm. 48 user bị gán vào cả hai nhóm -> loại.
2. **Kiểm tra cửa sổ quan sát**: conversion tính trong 14 ngày, nên user được tiếp xúc trong 14 ngày cuối
   của dữ liệu chưa đủ thời gian để chuyển đổi -> loại (1.426 user). Nếu giữ lại, tỷ lệ của cả hai nhóm bị kéo thấp.
3. **SRM (sample ratio mismatch)**: chia 50/50 có thực sự là 50/50 không? Dùng kiểm định chi bình phương.
   p rất nhỏ nghĩa là việc chia nhóm bị lỗi và *kết quả không đáng tin dù p-value chính ra đẹp*.
4. **Kiểm định tỷ lệ hai nhóm (z-test)** + khoảng tin cậy 95% cho chênh lệch.
5. **Doanh thu/user**: Welch t-test (không giả định hai nhóm cùng phương sai). Người không mua tính là 0.
6. **Cỡ mẫu**: cần bao nhiêu user mỗi nhóm để phát hiện chênh lệch 1,5 điểm phần trăm với power 80%?

## Kết quả (seed 42) và cách diễn giải
- Conversion 9,22% -> 10,48%, chênh +1,25 điểm phần trăm, p = 0,031: có ý nghĩa thống kê ở mức 5%.
- Khoảng tin cậy 95% là +0,12 đến +2,39 điểm phần trăm: rộng, nghĩa là mức tăng thật có thể rất nhỏ.
- Doanh thu/user không khác biệt có ý nghĩa (p = 0,34): chưa có bằng chứng chiến dịch kiếm thêm tiền trên mỗi user.
- Cần khoảng 6.260 user/nhóm, ta có 5.248 -> thí nghiệm hơi thiếu "lực" (underpowered).
- Ý nghĩa thống kê khác ý nghĩa kinh doanh: +1,25 điểm phần trăm có đáng chi phí gửi email không thì cần thêm dữ liệu chi phí.

## Khái niệm chính
- **p-value**: nếu thật sự không có khác biệt thì xác suất thấy chênh lệch lớn bằng này (hoặc lớn hơn) là bao nhiêu.
  Nó KHÔNG phải xác suất chiến dịch vô dụng.
- **Khoảng tin cậy 95%**: khoảng giá trị hợp lý cho chênh lệch thật. Nếu không chứa 0 thì tương ứng p < 0,05.
- **Power**: xác suất phát hiện được hiệu ứng *nếu nó có thật*. Mẫu nhỏ thì power thấp.
- **Relative lift** = chênh lệch / tỷ lệ nhóm đối chứng (+13,6%), khác với chênh lệch tuyệt đối (+1,25 điểm phần trăm).

## Câu hỏi phỏng vấn có thể gặp
- *Tại sao phải kiểm tra SRM trước?* Vì nếu chia nhóm lỗi, so sánh hai nhóm không còn công bằng.
- *Tại sao loại user chưa đủ 14 ngày?* Vì họ chưa có cơ hội chuyển đổi đầy đủ, làm thiên lệch kết quả.
- *p = 0,03 thì kết luận chiến dịch hiệu quả?* Chưa chắc: xem khoảng tin cậy, power, doanh thu/user, chi phí.
- *Dừng thí nghiệm sớm khi thấy p < 0,05 được không?* Không, "peeking" làm tăng tỷ lệ dương tính giả. Phải định trước cỡ mẫu.

## Lỗi dễ mắc
- Dùng số đơn thay vì số user làm mẫu số.
- Báo p-value mà không báo khoảng tin cậy hay cỡ hiệu ứng.
- Chạy nhiều chỉ số rồi chọn chỉ số "có ý nghĩa" (multiple testing).
