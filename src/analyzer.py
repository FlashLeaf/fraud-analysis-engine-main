import pandas as pd

def layer_wise_summary(df: pd.DataFrame) -> dict:
    summary = {}

    for layer, group in df.groupby("layer"):
        summary[layer] = {
            "total_transactions": len(group),
            "total_amount": group["amount"].sum(),
            "total_disputed": group["disputed_amount"].sum(),
            "low_value_count": group["low_value_txn"].sum(),
            "classification_breakup": (
                group.explode("txn_tags")["txn_tags"]
                .value_counts()
                .to_dict()
            )
        }

    return summary
