import pandas as pd


def identify_suspect_accounts(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # Consider only withdrawal / cash-out transactions
    withdrawal_tags = ["ATM Withdrawal", "POS Withdrawal", "AEPS Withdrawal"]

    df["is_withdrawal"] = df["txn_tags"].apply(
        lambda tags: any(tag in withdrawal_tags for tag in tags)
    )

    # Focus on deep layers (last 3 layers)
    max_layer = df["layer"].max()
    deep_layers = [max_layer, max_layer - 1, max_layer - 2]

    suspect_df = df[
        (df["is_withdrawal"] == True) &
        (df["layer"].isin(deep_layers))
    ]

    # Aggregate by destination account
    suspects = (
        suspect_df
        .groupby(
            ["dest_account", "bank_name", "ifsc"],
            dropna=False
        )
        .agg(
            total_withdrawals=("amount", "sum"),
            withdrawal_count=("amount", "count"),
            first_seen=("txn_date", "min"),
            last_seen=("txn_date", "max"),
            layers_involved=("layer", lambda x: sorted(x.unique().tolist())),
            low_value_txns=("low_value_txn", "sum")
        )
        .reset_index()
    )

    # Risk scoring (simple & explainable)
    suspects["risk_score"] = (
        suspects["withdrawal_count"] * 2 +
        suspects["low_value_txns"] * 3
    )

    # Sort by risk
    suspects = suspects.sort_values(
        by=["risk_score", "total_withdrawals"],
        ascending=False
    )

    return suspects
