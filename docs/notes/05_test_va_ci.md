# 05. Test dữ liệu và CI

## Test để làm gì
Tin vào "chạy không lỗi" là chưa đủ: query có thể chạy ra số sai. Test của project kiểm tra **tính đúng**:

| File test | Kiểm tra |
|-----------|----------|
| `test_staging.py` | Dữ liệu thô thật sự bẩn; sau staging không còn trùng, quantity <= 0, channel lộn xộn, city null |
| `test_marts_and_kpis.py` | Đối soát: tổng doanh thu bằng nhau giữa `fct_orders`, `fct_order_lines` và mọi bảng KPI; chứng minh JOIN sai grain làm doanh thu phình to; công thức AOV, margin |
| `test_cohort_and_rfm.py` | Retention tháng 0 = 100%; không có ô tương lai; mỗi khách có đúng một dòng RFM; điểm 1 đến 5; recency tối thiểu 1 ngày |
| `test_ab_test.py` | z-test và cỡ mẫu khớp với tính tay; SRM bắt được chia nhóm lệch; lọc user đúng |
| `test_reproducibility.py` | Cùng seed ra bảng giống hệt; chạy pipeline hai lần ra cùng kết quả |

Test chạy trên bộ dữ liệu nhỏ (1.500 khách) sinh ngay trong lúc test (`conftest.py`), nên chạy chỉ vài giây.

Một test hay: `test_raw_data_really_is_dirty` kiểm tra dữ liệu thô *có* lỗi. Nếu không có lỗi thì các test
làm sạch bên dưới "đúng" một cách vô nghĩa.

## CI (GitHub Actions, `.github/workflows/ci.yml`)
Mỗi lần push, GitHub tự chạy trên máy ảo sạch: cài thư viện -> `ruff` (kiểm tra phong cách code) -> `pytest` ->
`make all` (chạy toàn bộ từ đầu) -> chạy lại lần 2 và `diff` hai file kết quả để chắc chắn kết quả lặp lại được.
Máy sạch giúp bắt lỗi kiểu "chạy được trên máy tôi" (ví dụ quên thêm thư viện vào `requirements.txt`).

## Câu hỏi phỏng vấn có thể gặp
- *Bạn kiểm tra chất lượng dữ liệu bằng cách nào?* Kiểm tra khóa duy nhất, giá trị hợp lệ, toàn vẹn tham chiếu,
  đối soát tổng giữa các bảng.
- *Reconciliation là gì?* So cùng một con số tính từ hai đường khác nhau, phải bằng nhau.
- *CI cho project phân tích có ích gì?* Đảm bảo project chạy lại được từ đầu và số liệu không đổi ngoài ý muốn.

## Lỗi dễ mắc
- Sửa test cho khớp với kết quả sai thay vì sửa query. (Trong lúc làm, một test cỡ mẫu từng fail vì tôi ghi
  sai số kỳ vọng; cách đúng là tính tay lại để biết bên nào sai.)
