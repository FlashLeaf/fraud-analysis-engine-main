import pandas as pd

CASHOUT_TAGS = {
    "ATM Withdrawal",
    "POS Withdrawal",
    "AEPS Withdrawal",
    "Cheque Withdrawal",
    "Customer Service Withdrawal"
}

def extract_cashout_accounts(df: pd.DataFrame) -> pd.DataFrame:
    """
    Extracts accounts that performed confirmed cash-out operations.
    """

    df = df.copy()

    # Keep only cash-out transactions
    cashout_df = df[df["txn_tags"].apply(
        lambda tags: any(tag in CASHOUT_TAGS for tag in tags)
    )]

    if cashout_df.empty:
        return pd.DataFrame()

    grouped = cashout_df.groupby("dest_account")

    results = []

    for account, g in grouped:
        results.append({
            "dest_account": account,
            "bank_name": g["bank_name"].mode().iloc[0] if not g["bank_name"].isna().all() else "Unknown",
            "ifsc": g["ifsc"].mode().iloc[0] if not g["ifsc"].isna().all() else "Unknown",
            "withdrawal_methods": sorted(
                set(tag for tags in g["txn_tags"] for tag in tags if tag in CASHOUT_TAGS)
            ),
            "total_withdrawn_amount": round(g["amount"].sum(), 2),
            "withdrawal_count": len(g),
            "layers_involved": sorted(g["layer"].unique().tolist()),
            "first_withdrawal": g["txn_date"].min(),
            "last_withdrawal": g["txn_date"].max(),
        })

    result_df = pd.DataFrame(results)

    # Risk prioritization (simple, explainable rules)
    result_df["risk_priority"] = "MEDIUM"
    result_df.loc[
        (result_df["total_withdrawn_amount"] > 500000) |
        (result_df["withdrawal_count"] >= 5),
        "risk_priority"
    ] = "HIGH"

    return result_df.sort_values(
        by=["risk_priority", "total_withdrawn_amount"],
        ascending=[True, False]
    )

