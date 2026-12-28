import logging
logger = logging.getLogger(__name__)
import pandas as pd

from pathlib import Path
import pandas as pd

import sqlite3
from pathlib import Path
import pandas as pd


# Extract function
def extract(file_path):
    df = pd.read_csv(file_path, dtype=str)
    return df


df = extract("data/orders.csv")

def validate(df):
    raw_df = df.copy()
    df = df.copy()

    # Normalize text
    df["order_id"] = df["order_id"].str.strip()
    df["product"] = df["product"].str.strip()

    # Convert data types
    df["quantity"] = pd.to_numeric(
        df["quantity"], errors="coerce"
    )

    df["unit_price_thb"] = pd.to_numeric(
        df["unit_price_thb"], errors="coerce"
    )

    # Validation rules
    valid_order_id = (
        df["order_id"].notna()
        & df["order_id"].ne("")
    )

    valid_product = (
        df["product"].notna()
        & df["product"].ne("")
    )

    valid_quantity = (
        df["quantity"].notna()
        & (df["quantity"] > 0)
        & (df["quantity"] % 1 == 0)
    )

    valid_price = (
        df["unit_price_thb"].notna()
        & (df["unit_price_thb"] >= 0)
        & (df["unit_price_thb"] < float("inf"))
    )

    valid_mask = (
        valid_order_id
        & valid_product
        & valid_quantity
        & valid_price
    )

    # Detect duplicates
    duplicate_mask = pd.Series(False, index=df.index)

    duplicate_mask.loc[valid_mask] = (
        df.loc[valid_mask].duplicated(
            subset=["order_id"], keep="first"
        )
    )

    valid_mask = valid_mask & ~duplicate_mask

    # Separate records
    valid_df = df[valid_mask].copy()
    invalid_df = raw_df[~valid_mask].copy()

    # Generate error reasons
    error_reasons = pd.Series("", index=df.index)

    error_reasons.loc[~valid_order_id] += "Invalid order ID; "
    error_reasons.loc[~valid_product] += "Missing product; "
    error_reasons.loc[~valid_quantity] += "Invalid quantity; "
    error_reasons.loc[~valid_price] += "Invalid unit price; "
    error_reasons.loc[duplicate_mask] += "Duplicate order ID; "

    invalid_df["error_reason"] = (
        error_reasons.loc[invalid_df.index].str.rstrip("; ")
    )

    return valid_df, invalid_df

valid_df, invalid_df = validate(df)

# Display results
print("Valid Records:")
print(valid_df)

print("\nInvalid Records:")
print(invalid_df)

print("\nValidation Summary:")
print("Total records:", len(df))
print("Valid records:", len(valid_df))
print("Invalid records:", len(invalid_df))



# Create output directory
output_dir = Path("output")
output_dir.mkdir(parents=True, exist_ok=True)

# Export error report
error_report_path = output_dir / "error_report.csv"

invalid_df.to_csv(error_report_path, index=False)

print("\nError report saved to:", error_report_path)


def transform(df):
    df = df.copy()

    df["quantity"] = df["quantity"].astype(int)

    df["total_price_thb"] = (
        df["quantity"] * df["unit_price_thb"]
    )

    return df


valid_df = transform(valid_df)


print("\nTransformed Data:")
print(valid_df)

# Calculate summary
total_revenue = valid_df["total_price_thb"].sum()
total_quantity = valid_df["quantity"].sum()

print("\nSales Summary:")
print("Total orders:", len(valid_df))
print("Total quantity:", total_quantity)
print(f"Total revenue: {total_revenue:,.2f} THB")

# Export cleaned data
cleaned_data_path = output_dir / "cleaned_orders.csv"

valid_df.to_csv(cleaned_data_path, index=False)

print("\nCleaned data saved to:", cleaned_data_path)


def load(df, conn):
    # Create table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            order_id TEXT PRIMARY KEY NOT NULL,
            product TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price_thb REAL NOT NULL,
            total_price_thb REAL NOT NULL
        )
    """)

    # Insert records
    insert_query = """
        INSERT INTO orders (
            order_id,
            product,
            quantity,
            unit_price_thb,
            total_price_thb
        )
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(order_id) DO NOTHING
    """

    records = list(
        df[
            [
                "order_id",
                "product",
                "quantity",
                "unit_price_thb",
                "total_price_thb"
            ]
        ].itertuples(index=False, name=None)
    )

    conn.executemany(insert_query, records)
    conn.commit()


db_path = output_dir / "orders.db"
conn = sqlite3.connect(db_path)

load(valid_df, conn)


conn = sqlite3.connect(db_path)


# Create orders table
conn.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        order_id TEXT PRIMARY KEY NOT NULL,
        product TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        unit_price_thb REAL NOT NULL,
        total_price_thb REAL NOT NULL
    )
""")

conn.commit()


# Insert records without duplicate order IDs
insert_query = """
    INSERT INTO orders (
        order_id,
        product,
        quantity,
        unit_price_thb,
        total_price_thb
    )
    VALUES (?, ?, ?, ?, ?)
    ON CONFLICT(order_id) DO NOTHING
"""

records = list(
    valid_df[
        [
            "order_id",
            "product",
            "quantity",
            "unit_price_thb",
            "total_price_thb"
        ]
    ].itertuples(index=False, name=None)
)

conn.executemany(insert_query, records)
conn.commit()


print("\nData loaded into SQLite successfully.")

# Read data from database
query = "SELECT * FROM orders"

result = pd.read_sql_query(query, conn)

print("\nDatabase Records:")
print(result)



def generate_report(conn):
    sales_query = """
        SELECT
            product,
            COUNT(*) AS total_orders,
            SUM(quantity) AS total_quantity,
            SUM(total_price_thb) AS total_revenue
        FROM orders
        GROUP BY product
        ORDER BY total_revenue DESC
    """

    sales_report = pd.read_sql_query(sales_query, conn)

    return sales_report


sales_report = generate_report(conn)

print("\nSales Report by Product:")
print(sales_report)

sales_report_path = output_dir / "sales_report.csv"

sales_report.to_csv(sales_report_path, index=False)

print("\nSales report saved to:", sales_report_path)

conn.close()



def main():
    logger.info("Pipeline started")

    input_path = Path("data/orders.csv")
    output_dir = Path("output")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Extract
    df = extract(input_path)
    logger.info("Extracted %d records", len(df))

    # Validate
    valid_df, invalid_df = validate(df)

    logger.info("Valid records: %d", len(valid_df))

    if not invalid_df.empty:
        logger.warning(
            "Rejected %d invalid records",
            len(invalid_df)
        )

    invalid_df.to_csv(
        output_dir / "error_report.csv",
        index=False
    )

    # Transform
    valid_df = transform(valid_df)
    logger.info("Data transformation completed")

    valid_df.to_csv(
        output_dir / "cleaned_orders.csv",
        index=False
    )

    # Load
    conn = sqlite3.connect(output_dir / "orders.db")

    try:
        load(valid_df, conn)
        logger.info("Database load completed")

        # Generate report
        sales_report = generate_report(conn)

        sales_report.to_csv(
            output_dir / "sales_report.csv",
            index=False
        )

        total_revenue = sales_report["total_revenue"].sum()

        logger.info("Total revenue: %,.2f THB".replace(",", ""), total_revenue)
        logger.info("Sales report generated")

    finally:
        conn.close()
        logger.info("Database connection closed")

    logger.info("Pipeline completed successfully")



if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    main()

    try:
        main()
    except Exception:
        logger.exception("Pipeline failed")
        raise SystemExit(1)