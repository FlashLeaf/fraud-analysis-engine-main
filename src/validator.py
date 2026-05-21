# src/validator.py

REQUIRED_COLUMNS = {
    "txn_date",
    "amount",
    "disputed_amount",
    "bank_name",
    "ifsc",
    "layer",
    "dest_account",
    "remarks"
}


def validate_input(df):
    """
    Hard validation of input dataframe.
    Execution must STOP if validation fails.
    """

    # 1. Required columns check
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    # 2. Amount sanity
    if df["amount"].isnull().any():
        raise ValueError("Null values found in amount column")

    # 3. Layer sanity
    if df["layer"].min() < 1:
        raise ValueError("Invalid layer values detected")

    # 4. Empty dataset check
    if df.empty:
        raise ValueError("Input dataset is empty")

    return True
