import argparse
from cashout import extract_cashout_accounts

from loader import load_file
from normalizer import normalize_columns
from cleaner import clean_data
from classifier import apply_classification

from validator import validate_input
from analyzer import layer_wise_summary
from reporter import generate_integrated_leads
from narrative import generate_executive_narrative
from suspects import identify_suspect_accounts

from Transaction_flow import build_transaction_flow_graph

def classification_audit(df, sample_size=20):
    """
    Returns a random sample of remarks and their assigned txn_tags
    for manual verification.
    """
    actual_size = min(sample_size, len(df))
    sample = df.sample(actual_size, random_state=42)
    return sample[["remarks", "txn_tags"]]


def parse_args():
    parser = argparse.ArgumentParser(
        description="Fraud Analysis Engine – Bank Transaction Analysis"
    )
    parser.add_argument(
        "--data",
        type=str,
        default="data/bank_data.xlsx",
        help="Path to bank CSV/Excel file"
    )
    return parser.parse_args()


if __name__ == "__main__":

    print("--- Starting Fraud Analysis Engine ---")

    # -----------------------------
    # Load input
    # -----------------------------
    args = parse_args()
    loaded_data = load_file(args.data)

    import pandas as pd

    if isinstance(loaded_data, dict):
        print(f"Detected multiple sheets in Excel workbook: {list(loaded_data.keys())}")
        valid_sheets = []
        for name, sheet_df in loaded_data.items():
            try:
                # Normalize & Clean each sheet individually
                normalized_sheet = normalize_columns(sheet_df)
                cleaned_sheet = clean_data(normalized_sheet)
                # Validate sheet content
                validate_input(cleaned_sheet)
                print(f"  - Sheet '{name}': Loaded and validated successfully ({len(cleaned_sheet)} transactions)")
                valid_sheets.append(cleaned_sheet)
            except Exception as e:
                print(f"  - Sheet '{name}': Skipped (not a valid transaction sheet). Reason: {e}")
        
        if not valid_sheets:
            raise ValueError("No sheets in the Excel file contain valid transaction data.")
        
        df = pd.concat(valid_sheets, ignore_index=True)
        print(f"Merged {len(valid_sheets)} sheets into a single dataset with {len(df)} transactions.")
    else:
        df = loaded_data
        # -----------------------------
        # Normalize & Clean
        # -----------------------------
        df = normalize_columns(df)
        print("Normalized columns:", list(df.columns))
        # -----------------------------
        # Clean Data
        # -----------------------------
        df = clean_data(df)
        print("Cleaned columns:", list(df.columns))
        # -----------------------------
        # HARD VALIDATION (STOP if fails)
        # -----------------------------
        validate_input(df)

    # -----------------------------
    # Classification
    # -----------------------------
    df = apply_classification(df)

    print("\nClassification sample:")
    print(df[["remarks", "txn_tags", "low_value_txn"]].head())

    # -----------------------------
    # 🔴 CLASSIFICATION AUDIT (MANDATORY)
    # -----------------------------
    print("\n================ CLASSIFICATION AUDIT SAMPLE ================\n")
    print(classification_audit(df, sample_size=15))

    # -----------------------------
    # Layer-wise analysis
    # -----------------------------
    summary = layer_wise_summary(df)

    print("\nLayer-wise Analysis Summary:")
    for layer, data in summary.items():
        print(f"\nLayer {layer}:")
        for k, v in data.items():
            print(f"  {k}: {v}")

    # -----------------------------
    # Integrated Leads
    # -----------------------------
    integrated_leads = generate_integrated_leads(df)

    print("\n================ TOP INTEGRATED INVESTIGATIVE LEADS ================")
    for idx, lead in enumerate(integrated_leads, 1):
        print(f"\nLEAD {idx}:")
        print(f"  Time Window        : {lead['time_window']}")
        print(f"  Total Transactions : {lead['total_transactions']}")
        print(f"  Total Amount       : INR {lead['total_amount']}")
        print(f"  Disputed Amount    : INR {lead['disputed_amount']}")
        print(f"  Layers Involved    : {lead['layers_involved']}")
        print(f"  Top Banks          : {lead['top_banks']}")
        print(f"  Top IFSCs          : {lead['top_ifscs']}")
        print(f"  Exit Channels      : {lead['exit_channels']}")
        print(f"  Why Important      : {lead['why_important']}")
        print(f"  Recommended Action : {lead['recommended_action']}")

    # -----------------------------
    # Executive Narrative
    # -----------------------------
    narrative = generate_executive_narrative(summary, integrated_leads)

    print("\n================ EXECUTIVE INVESTIGATION NARRATIVE ================\n")
    print(narrative.replace("₹", "INR "))

    # -----------------------------
    # Suspect Accounts
    # -----------------------------
    suspects_df = identify_suspect_accounts(df)

    print("\n================ IDENTIFIED BENEFICIARY / SUSPECT ACCOUNTS ================\n")

    display_columns = [
        "dest_account",
        "bank_name",
        "ifsc",
        "total_withdrawals",
        "withdrawal_count",
        "layers_involved",
        "first_seen",
        "last_seen",
        "low_value_txns",
        "risk_score"
    ]
cashout_df = extract_cashout_accounts(df)

print("\n================ CONFIRMED CASH-OUT ACCOUNTS (ACTIONABLE) ================\n")

if cashout_df.empty:
    print("No confirmed cash-out accounts detected.")
else:
    display_cols = [
        "dest_account",
        "bank_name",
        "ifsc",
        "withdrawal_methods",
        "total_withdrawn_amount",
        "withdrawal_count",
        "layers_involved",
        "first_withdrawal",
        "last_withdrawal",
        "risk_priority"
    ]
    

    print(cashout_df[display_cols].head(15))
    print(suspects_df[display_columns].head(10))

# -----------------------------
# TRANSACTION FLOW GRAPH (DISPUTED AMOUNT)
# -----------------------------
print("\nGenerating transaction flow graph (based on disputed amount)...")
assert df["disputed_amount"].sum() > 0, "No disputed amount found"
assert df["dest_account"].isna().sum() == 0, "Missing destination accounts"

import os
os.makedirs("outputs", exist_ok=True)

build_transaction_flow_graph(
    df,
    output_file="outputs/transaction_flow.html"
)

print("Transaction flow graph saved to outputs/transaction_flow.html")
from exporter_word import export_word_report

export_word_report(summary, integrated_leads, suspects_df, cashout_df, df)
