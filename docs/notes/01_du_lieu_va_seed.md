# 01. Dữ liệu mô phỏng và seed

## Làm gì
`src/generate_data.py` tạo 5 file CSV: khách hàng, sản phẩm, đơn hàng, dòng sản phẩm của đơn,
và kết quả thí nghiệm A/B.

## Tại sao mô phỏng thay vì tải dữ liệu thật
- Biết trước "đáp án" (xem `docs/ground_truth.md`): sau khi phân tích xong, ta kiểm tra được SQL
  có tìm đúng quy luật không. Với dữ liệu thật không có đáp án để đối chiếu.
- Chủ động cài lỗi dữ liệu (đơn trùng, city rỗng, quantity âm...) để phần làm sạch có việc thật.
- Không dính vấn đề bản quyền hay quyền riêng tư.

Cái giá phải trả: dữ liệu mô phỏng "sạch quy luật" hơn dữ liệu thật. Vì vậy README ghi rõ đây là
dữ liệu mô phỏng. Khi đi phỏng vấn hãy nói thẳng điều này, đừng để họ tự phát hiện.

## Khái niệm chính
- **Seed**: số khởi tạo của bộ sinh số ngẫu nhiên. Cùng seed thì cùng dữ liệu. Nhờ vậy số trong
  README kiểm chứng lại được.
- **Ground truth**: sự thật mà ta tự cài vào dữ liệu. Chỉ dùng để *kiểm tra*, tuyệt đối không dùng
  để chỉnh query cho "ra đúng kết quả".
- **Lỗi dữ liệu cài sẵn**: giống lỗi thật: trùng lặp, thiếu giá trị, viết hoa/thường lộn xộn, giá trị vô lý.

## Câu hỏi phỏng vấn có thể gặp
- *Dữ liệu này lấy ở đâu?* Mô phỏng, có seed, có lý do (nêu 3 lý do ở trên).
- *Làm sao biết phân tích của bạn đúng?* So với ground truth, đối soát tổng doanh thu giữa các bảng,
  có test tự động.

## Lỗi dễ mắc
- Sửa generator sau khi thấy kết quả để cho "đẹp" (tự lừa mình). Quyết định tham số trước, báo cáo sau.
