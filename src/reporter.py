import pandas as pd


def generate_integrated_leads(df: pd.DataFrame, top_n: int = 5) -> list:
    leads = []

    # Ensure date column exists
    if "txn_date" not in df.columns:
        return leads

    df = df.copy()
    df["txn_day"] = df["txn_date"].dt.date

    # Group by date
    date_groups = df.groupby("txn_day")

    # Rank dates by total amount
    ranked_dates = (
        date_groups["amount"]
        .sum()
        .sort_values(ascending=False)
        .head(top_n)
    )

    for day, total_amount in ranked_dates.items():
        day_df = df[df["txn_day"] == day]

        total_txns = len(day_df)
        disputed_amount = day_df["disputed_amount"].sum()

        # Banks
        top_banks = (
            day_df["bank_name"]
            .value_counts()
            .head(3)
            .to_dict()
        )

        # IFSCs
        top_ifscs = (
            day_df["ifsc"]
            .value_counts()
            .head(3)
            .to_dict()
        )

        # Layers
        layers = sorted(day_df["layer"].unique().tolist())

        # Exit channels
        exit_breakup = (
            day_df.explode("txn_tags")["txn_tags"]
            .value_counts()
            .to_dict()
        )

        atm = exit_breakup.get("ATM Withdrawal", 0)
        pos = exit_breakup.get("POS Withdrawal", 0)

        leads.append({
            "time_window": str(day),
            "total_transactions": total_txns,
            "total_amount": round(total_amount, 2),
            "disputed_amount": round(disputed_amount, 2),
            "layers_involved": layers,
            "top_banks": top_banks,
            "top_ifscs": top_ifscs,
            "exit_channels": {
                "ATM": atm,
                "POS": pos
            },
            "why_important": (
                "High-value coordinated fund movement with active cash-out indicators"
                if atm + pos > 0 else
                "High-value fund movement requiring further beneficiary tracing"
            ),
            "recommended_action": (
                "Obtain ATM/POS logs, CCTV footage, and merchant KYC for this date"
                if atm + pos > 0 else
                "Seek beneficiary account details and transaction trails for this date"
            )
        })

    return leads