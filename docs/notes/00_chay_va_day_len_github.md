# 00. Chạy project và đưa lên GitHub

## Cài đặt (Python 3.13.3 trên máy bạn là ổn)

```bash
cd ecommerce-analytics
python -m venv .venv
.venv\Scripts\activate          # Windows. macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Chạy

Windows thường không có `make`, nên gõ tay 4 lệnh này (đúng thứ tự):

```bash
python src/generate_data.py --seed 42 --customers 12000   # sinh 5 file CSV vào data/raw
python src/build_warehouse.py                             # nạp CSV vào DuckDB, chạy 5 file SQL
python src/ab_test.py                                     # phân tích A/B test
python src/make_report.py                                 # vẽ biểu đồ + viết reports/insights.md
python -m pytest -q                                       # 35 test, phải xanh hết
```

Chạy xong bạn sẽ có: `reports/insights.md`, `reports/tables/*.csv`, `docs/images/*.png`.
Muốn chạy lại từ đầu: xóa `data/raw/*.csv` và `data/warehouse.duckdb` rồi chạy lại. Cùng seed thì
ra đúng cùng số liệu (có test kiểm tra điều này).

## Đưa lên GitHub

1. Tạo repo mới trên GitHub, tên gợi ý `ecommerce-analytics-sql` (không tick "Add README").
2. Trong thư mục project:

```bash
git init
git add .
git commit -m "add project structure and data generator"
git branch -M main
git remote add origin https://github.com/<ten-ban>/ecommerce-analytics-sql.git
git push -u origin main
```

3. Mở tab **Actions** của repo: workflow `ci` tự chạy (lint, test, chạy lại toàn bộ phân tích,
   so sánh 2 lần chạy). Chờ dấu tích xanh. Nếu đỏ thì bấm vào xem dòng lỗi.
4. Chụp màn hình dấu xanh nếu muốn, hoặc thêm badge vào README:
   `![ci](https://github.com/<ten-ban>/ecommerce-analytics-sql/actions/workflows/ci.yml/badge.svg)`

Lời khuyên: đừng đẩy cả project lên bằng một commit khổng lồ. Hãy tách thành nhiều commit nhỏ theo
từng bước (xem mục 06), người xem repo sẽ thấy quá trình làm thật.

## Cách tự làm lại để hiểu sâu (khuyến nghị)

Đừng chỉ chạy. Làm lại theo thứ tự này, mỗi bước chạy được rồi mới sang bước sau:

1. `sql/01_staging.sql`: tự nhìn CSV thô, viết lại từng câu làm sạch. Đọc ghi chú 02.
2. `sql/02_marts.sql`: đọc ghi chú 02 về grain, tự viết lại `fct_orders`.
3. `sql/03_kpis.sql`: mỗi bảng KPI viết một lần, so kết quả với file trong `reports/tables`.
4. `sql/04_cohort.sql`, `sql/05_rfm.sql`: đọc ghi chú 03.
5. `src/ab_test.py`: đọc ghi chú 04, tự tính tay một ví dụ nhỏ rồi so với hàm.
6. `tests/`: đọc ghi chú 05.

Mẹo: có thể bỏ qua phần `generate_data.py` khi làm lại (chỉ cần hiểu nó làm gì, xem ghi chú 01).
