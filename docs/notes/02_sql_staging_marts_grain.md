# 02. SQL: staging, marts và grain

## Làm gì
Dữ liệu đi qua 3 tầng: `raw_*` (nguyên bản CSV) -> `stg_*` (làm sạch) -> `fct_*`/`dim_*` (bảng để phân tích)
-> `rpt_*` (bảng kết quả).

## Staging: mỗi dòng SQL xử lý một lỗi cụ thể
| Lỗi | Cách xử lý | Vì sao |
|-----|-----------|--------|
| Đơn bị trùng | `ROW_NUMBER() OVER (PARTITION BY order_id ...)`, giữ dòng số 1 | Trùng hoàn toàn nên giữ dòng nào cũng được |
| `channel` = 'ADS', ' organic ' | `LOWER(TRIM(channel))` | Nếu không, GROUP BY coi 'ads' và 'ADS' là hai kênh |
| `city` rỗng | `COALESCE(NULLIF(TRIM(city),''),'Unknown')` | Gán nhãn thay vì xóa, để không mất khách |
| `quantity <= 0` | Xóa dòng | Không biết số lượng thật nên không "sửa" được |

## Khái niệm quan trọng nhất: GRAIN
**Grain = mỗi dòng của bảng đại diện cho cái gì.**
- `fct_order_lines`: 1 dòng = 1 sản phẩm trong 1 đơn.
- `fct_orders`: 1 dòng = 1 đơn.

Một đơn 1.000.000đ có 3 sản phẩm. Nếu JOIN `fct_orders` với `fct_order_lines` rồi cộng giá trị đơn,
bạn được 3.000.000đ (sai, nhân 3). Quy tắc:
- Hỏi theo đơn (doanh thu tháng, AOV, tỷ lệ hủy): dùng `fct_orders`.
- Hỏi theo sản phẩm/danh mục: dùng `fct_order_lines`.
- Cần cả hai: cộng dồn dòng sản phẩm về cấp đơn *trước*, rồi mới JOIN (đúng như `fct_orders` đang làm).

Test `test_joining_lines_onto_orders_would_double_count` chứng minh lỗi này bằng số thật.

## Các hàm SQL xuất hiện
`ROW_NUMBER`, `LAG`, `NTILE`, `SUM() OVER ()` (tính tỷ trọng), CTE (`WITH`), `COUNT(*) FILTER (WHERE ...)`,
`DATE_TRUNC`, `DATE_DIFF`, `LEFT JOIN`.

## Câu hỏi phỏng vấn có thể gặp
- *Grain là gì, tại sao quan trọng?* Xem trên. Nêu ví dụ đơn 3 sản phẩm.
- *ROW_NUMBER khác RANK, DENSE_RANK thế nào?* ROW_NUMBER luôn cho số khác nhau (1,2,3), RANK bằng nhau
  thì cùng hạng và nhảy số (1,1,3), DENSE_RANK cùng hạng không nhảy số (1,1,2).
- *INNER JOIN và LEFT JOIN khác gì? Bạn dùng LEFT JOIN ở đâu?* `dim_customers` dùng LEFT JOIN để giữ cả
  khách chưa mua lần nào.
- *Doanh thu có tính đơn hủy không?* Không. Định nghĩa nằm ở `docs/metric_definitions.md`.

## Lỗi dễ mắc
- Quên điều kiện `status = 'completed'` ở một bảng KPI nên mỗi bảng ra một con số.
- Tính tổng sau khi JOIN khác grain.
- `COUNT(*)` thay vì `COUNT(DISTINCT customer_id)` khi đếm khách.
