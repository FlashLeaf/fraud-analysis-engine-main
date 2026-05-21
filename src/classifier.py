import pandas as pd

CLASSIFICATION_RULES = {
    "ATM Withdrawal": [
        "ATM", "CASH WDL", "CASH WITHDRAWAL"
    ],
    "Cheque Withdrawal": [
        "CHEQUE", "CHQ", "CLEARING"
    ],
    "POS Withdrawal": [
        "POS", "MERCHANT", "SWIPE"
    ],
    "AEPS Withdrawal": [
        "AEPS", "AADHAAR", "MICRO ATM"
    ],
    "Refund Completed": [
        "REFUND", "REVERSED", "REVERSAL"
    ],
    "Transaction on Hold": [
        "HOLD", "BLOCKED", "PENDING"
    ]
}


def classify_remark(remark: str) -> list:
    """
    Returns a list of classification tags for a transaction
    """
    tags = []

    remark = str(remark).upper()

    for category, keywords in CLASSIFICATION_RULES.items():
        for kw in keywords:
            if kw in remark:
                tags.append(category)
                break

    if not tags:
        tags.append("Other")

    return tags


def apply_classification(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # Apply remark-based classification
    df["txn_tags"] = df["remarks"].apply(classify_remark)

    # Low value transaction flag
    df["low_value_txn"] = df["amount"] < 500

    return df
