"""The staging layer must remove every problem injected by generate_data.add_dirt()."""
from conftest import scalar


def test_raw_data_really_is_dirty(warehouse):
    # if this fails the cleaning tests below prove nothing
    assert scalar(warehouse, "SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM raw_orders") > 0
    assert scalar(warehouse, "SELECT COUNT(*) FROM raw_order_items WHERE quantity <= 0") > 0
    assert scalar(warehouse, "SELECT COUNT(*) FROM raw_customers WHERE city IS NULL") > 0


def test_order_id_is_unique_after_staging(warehouse):
    assert scalar(warehouse, "SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM stg_orders") == 0


def test_no_invalid_quantity_or_price(warehouse):
    assert scalar(warehouse, "SELECT COUNT(*) FROM stg_order_items "
                             "WHERE quantity <= 0 OR unit_price_vnd <= 0") == 0


def test_channel_is_clean(warehouse):
    channels = {row[0] for row in warehouse.execute(
        "SELECT DISTINCT channel FROM stg_customers").fetchall()}
    assert channels == {"organic", "ads", "social", "referral"}


def test_missing_city_is_labelled_not_dropped(warehouse):
    assert scalar(warehouse, "SELECT COUNT(*) FROM stg_customers WHERE city IS NULL") == 0
    assert scalar(warehouse, "SELECT COUNT(*) FROM stg_customers") == \
        scalar(warehouse, "SELECT COUNT(*) FROM raw_customers")


def test_every_order_belongs_to_a_known_customer(warehouse):
    assert scalar(warehouse, "SELECT COUNT(*) FROM fct_orders o "
                             "LEFT JOIN dim_customers c USING (customer_id) "
                             "WHERE c.customer_id IS NULL") == 0
