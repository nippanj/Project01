import sqlite3
import pandas as pd

from pipeline import validate, transform, load


def test_transform_calculates_total():
    df = pd.DataFrame({
        "order_id": ["ORD-001"],
        "product": ["Keyboard"],
        "quantity": [2],
        "unit_price_thb": [450]
    })

    result = transform(df)

    assert result["total_price_thb"].iloc[0] == 900
def test_valid_order():
    df = pd.DataFrame({
        "order_id": ["ORD-001"],
        "product": ["Keyboard"],
        "quantity": [2],
        "unit_price_thb": [450]
    })

    valid_df, invalid_df = validate(df)

    assert len(valid_df) == 1
    assert len(invalid_df) == 0

def test_negative_quantity():
    df = pd.DataFrame({
        "order_id": ["ORD-001"],
        "product": ["Keyboard"],
        "quantity": [-2],
        "unit_price_thb": [450]
    })

    valid_df, invalid_df = validate(df)

    assert len(valid_df) == 0
    assert len(invalid_df) == 1
    assert "Invalid quantity" in invalid_df.iloc[0]["error_reason"]

def test_duplicate_order():
    df = pd.DataFrame({
        "order_id": ["ORD-001", "ORD-001"],
        "product": ["Keyboard", "Keyboard"],
        "quantity": [2, 2],
        "unit_price_thb": [450, 450]
    })

    valid_df, invalid_df = validate(df)

    assert len(valid_df) == 1
    assert len(invalid_df) == 1
    assert "Duplicate order ID" in invalid_df.iloc[0]["error_reason"]

def test_load_idempotency():
    df = pd.DataFrame({
        "order_id": ["ORD-001"],
        "product": ["Keyboard"],
        "quantity": [2],
        "unit_price_thb": [450],
        "total_price_thb": [900]
    })

    conn = sqlite3.connect(":memory:")

    try:
        load(df, conn)
        load(df, conn)

        result = conn.execute("""
            SELECT COUNT(*), SUM(total_price_thb)
            FROM orders
        """).fetchone()

        assert result[0] == 1
        assert result[1] == 900

    finally:
        conn.close()