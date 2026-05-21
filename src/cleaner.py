import pandas as pd


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # --- Clean amount fields ---
    for col in ["amount", "disputed_amount"]:
        if col in df.columns:
            df[col] = (
                df[col]
                .astype(str)
                .str.replace(",", "", regex=False)
                .str.strip()
            )
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    # --- Clean transaction date ---
    if "txn_date" in df.columns:
        df["txn_date"] = pd.to_datetime(
            df["txn_date"],
            errors="coerce",
            dayfirst=True
        )

    # --- Clean bank action date (optional column) ---
    if "date of action" in df.columns:
        df["date of action"] = pd.to_datetime(
            df["date of action"],
            errors="coerce",
            dayfirst=True
        )

    # --- Clean layer ---
    if "layer" in df.columns:
        df["layer"] = pd.to_numeric(df["layer"], errors="coerce").fillna(1).astype(int)

    # -----------------------------
    # 🔒 CLEANING VERIFICATION (SAFE)
    # -----------------------------
    if "txn_date" in df.columns:
        assert df["txn_date"].dtype.kind == "M", "txn_date not parsed correctly"

    if "amount" in df.columns:
        assert df["amount"].dtype.kind in "fi", "amount is not numeric"

    if "layer" in df.columns:
        assert df["layer"].dtype.kind in "iu", "layer is not integer"

    return df


