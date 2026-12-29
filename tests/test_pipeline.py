import sqlite3
import pandas as pd
import pytest

from pipeline import validate, transform, load, main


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


@pytest.mark.parametrize(
    "column, value, expected_error",
    [
        ("product", "", "Missing product"),
        ("quantity", "abc", "Invalid quantity"),
        ("quantity", 1.5, "Invalid quantity"),
        ("quantity", 0, "Invalid quantity"),
        ("unit_price_thb", -100, "Invalid unit price"),
        ("order_id", "", "Invalid order ID"),
    ]
)
def test_invalid_orders(column, value, expected_error):
    order = {
        "order_id": "ORD-001",
        "product": "Keyboard",
        "quantity": 2,
        "unit_price_thb": 450
    }

    order[column] = value

    df = pd.DataFrame([order])

    valid_df, invalid_df = validate(df)

    assert len(valid_df) == 0
    assert len(invalid_df) == 1
    assert expected_error in invalid_df.iloc[0]["error_reason"]


def test_pipeline_end_to_end(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    data_dir = tmp_path / "data"
    data_dir.mkdir()

    input_file = data_dir / "orders.csv"

    input_file.write_text(
        "order_id,product,quantity,unit_price_thb\n"
        "ORD-001,Keyboard,2,450\n"
        "ORD-002,Mouse,1,250\n"
        "ORD-003,Cable,-1,120\n",
        encoding="utf-8"
    )

    # Run pipeline twice
    main()
    main()

    output_dir = tmp_path / "output"

    assert (output_dir / "orders.db").exists()
    assert (output_dir / "cleaned_orders.csv").exists()
    assert (output_dir / "error_report.csv").exists()
    assert (output_dir / "sales_report.csv").exists()

    report = pd.read_csv(
        output_dir / "sales_report.csv"
    )

    assert report["total_orders"].sum() == 2
    assert report["total_revenue"].sum() == 1150

    errors = pd.read_csv(
        output_dir / "error_report.csv"
    )

    assert len(errors) == 1
    assert errors.iloc[0]["order_id"] == "ORD-003"
