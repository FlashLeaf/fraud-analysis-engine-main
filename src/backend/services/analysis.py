import os
import pandas as pd
import base64
import json
from typing import Dict, Any

from src.cashout import extract_cashout_accounts
from src.loader import load_file
from src.normalizer import normalize_columns
from src.cleaner import clean_data
from src.classifier import apply_classification
from src.validator import validate_input
from src.analyzer import layer_wise_summary
from src.reporter import generate_integrated_leads
from src.narrative import generate_executive_narrative
from src.suspects import identify_suspect_accounts
from src.Transaction_flow import build_transaction_flow_graph
from src.exporter_word import export_word_report

def process_fraud_analysis(file_path: str) -> Dict[str, Any]:
    """
    Executes the entire forensic fraud analysis pipeline and returns a dictionary 
    matching the AnalysisResultOut schema.
    """
    loaded_data = load_file(file_path)
    sheet_log = []
    
    if isinstance(loaded_data, dict):
        valid_sheets = []
        for name, sheet_df in loaded_data.items():
            try:
                normalized_sheet = normalize_columns(sheet_df)
                cleaned_sheet = clean_data(normalized_sheet)
                validate_input(cleaned_sheet)
                valid_sheets.append(cleaned_sheet)
                sheet_log.append(f"✅ Loaded sheet '{name}': successfully parsed {len(cleaned_sheet)} records.")
            except Exception as e:
                sheet_log.append(f"⚠️ Skipped sheet '{name}': not a valid transaction sheet (Reason: {e})")
        
        if not valid_sheets:
            raise ValueError("No valid transaction sheets were detected in this Excel workbook.")
        
        df = pd.concat(valid_sheets, ignore_index=True)
    else:
        df = normalize_columns(loaded_data)
        df = clean_data(df)
        validate_input(df)
        sheet_log.append(f"✅ Successfully loaded flat file statement: parsed {len(df)} records.")
    
    df = apply_classification(df)
    summary = layer_wise_summary(df)
    integrated_leads = generate_integrated_leads(df)
    narrative = generate_executive_narrative(summary, integrated_leads)
    suspects_df = identify_suspect_accounts(df)
    cashout_df = extract_cashout_accounts(df)
    
    # Generate Output Files
    os.makedirs("outputs", exist_ok=True)
    graph_path = "outputs/transaction_flow.html"
    build_transaction_flow_graph(df, output_file=graph_path)
    
    export_word_report(summary, integrated_leads, suspects_df, cashout_df, df)
    word_path = "outputs/Fraud_Investigation_Report_POLICE.docx"
    
    # Write CSVs to disk
    cashout_csv_path = "outputs/cashout_accounts.csv"
    if not cashout_df.empty:
        cashout_df.to_csv(cashout_csv_path, index=False)
    else:
        with open(cashout_csv_path, "w") as f:
            f.write("")
            
    suspects_csv_path = "outputs/suspect_accounts.csv"
    if not suspects_df.empty:
        suspects_df.to_csv(suspects_csv_path, index=False)
    else:
        with open(suspects_csv_path, "w") as f:
            f.write("")
        
    total_traced = float(df["amount"].sum()) if "amount" in df.columns else 0.0
    total_disputed = float(df["disputed_amount"].sum()) if "disputed_amount" in df.columns else 0.0
    if pd.isna(total_traced): total_traced = 0.0
    if pd.isna(total_disputed): total_disputed = 0.0
    
    suspect_count = len(suspects_df) if not suspects_df.empty else 0
    cashout_count = len(cashout_df) if not cashout_df.empty else 0

    def clean_df(d: pd.DataFrame) -> list:
        if d.empty: return []
        return json.loads(d.to_json(orient="records", date_format="iso"))

    return {
        "total_traced": total_traced,
        "total_disputed": total_disputed,
        "suspect_count": suspect_count,
        "cashout_count": cashout_count,
        "narrative": narrative,
        "sheet_log": sheet_log,
        "integrated_leads": integrated_leads if integrated_leads else [],
        "suspect_accounts": clean_df(suspects_df),
        "cashout_accounts": clean_df(cashout_df),
        "flow_network_html_path": graph_path,
        "word_report_docx_path": word_path,
        "cashout_csv_path": cashout_csv_path,
        "suspects_csv_path": suspects_csv_path
    }
