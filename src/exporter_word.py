from docx import Document
from datetime import datetime


def export_word_report(
    summary,
    leads,
    suspects_df,
    cashout_df,
    df,
    output_path="outputs/Fraud_Investigation_Report_POLICE.docx"
):
    doc = Document()

    # =====================================================
    # 1. CASE SNAPSHOT
    # =====================================================
    doc.add_heading("FINANCIAL FRAUD INVESTIGATION – SNAPSHOT", level=1)

    total_amount = sum(v["total_amount"] for v in summary.values())
    total_disputed = sum(v["total_disputed"] for v in summary.values())

    table = doc.add_table(rows=5, cols=2)
    table.style = "Table Grid"

    table.cell(0, 0).text = "Report Generated On"
    table.cell(0, 1).text = str(datetime.now())

    table.cell(1, 0).text = "Total Layers Identified"
    table.cell(1, 1).text = str(len(summary))

    table.cell(2, 0).text = "Total Transactions"
    table.cell(2, 1).text = str(len(df))

    table.cell(3, 0).text = "Total Amount Traced"
    table.cell(3, 1).text = f"₹{round(total_amount,2)}"

    table.cell(4, 0).text = "Total Suspected Fraud Amount (Disputed)"
    table.cell(4, 1).text = f"₹{round(total_disputed,2)}"

    # =====================================================
    # 2. LAYER-WISE FRAUD FLOW
    # =====================================================
    doc.add_page_break()
    doc.add_heading("LAYER-WISE FRAUD FLOW (DISPUTED AMOUNT FOCUS)", level=2)

    table = doc.add_table(rows=1, cols=6)
    table.style = "Table Grid"

    hdr = table.rows[0].cells
    hdr[0].text = "Layer"
    hdr[1].text = "Transactions"
    hdr[2].text = "Total Amount"
    hdr[3].text = "Disputed Amount"
    hdr[4].text = "Low-Value Txns (<₹500)"
    hdr[5].text = "Inference"

    for layer, d in summary.items():
        row = table.add_row().cells
        row[0].text = str(layer)
        row[1].text = str(d["total_transactions"])
        row[2].text = f"₹{round(d['total_amount'],2)}"
        row[3].text = f"₹{round(d['total_disputed'],2)}"
        row[4].text = str(d["low_value_count"])
        row[5].text = "Layering / Dispersion" if layer >= 3 else "Initial Transfer"

    # =====================================================
    # 3. PEAK FRAUD DATES
    # =====================================================
    doc.add_page_break()
    doc.add_heading("PEAK FRAUD ACTIVITY DATES", level=2)

    table = doc.add_table(rows=1, cols=5)
    table.style = "Table Grid"

    hdr = table.rows[0].cells
    hdr[0].text = "Date"
    hdr[1].text = "Transactions"
    hdr[2].text = "Disputed Amount"
    hdr[3].text = "Cash-out Seen"
    hdr[4].text = "Action Priority"

    for lead in leads:
        row = table.add_row().cells
        row[0].text = str(lead["time_window"])
        row[1].text = str(lead["total_transactions"])
        row[2].text = f"₹{round(lead['disputed_amount'],2)}"
        row[3].text = "YES" if lead["exit_channels"] else "NO"
        row[4].text = "HIGH"

    # =====================================================
    # 4. CONFIRMED CASH-OUT ACCOUNTS (MOST IMPORTANT)
    # =====================================================
    doc.add_page_break()
    doc.add_heading("CONFIRMED CASH-OUT ACCOUNTS (ACTION REQUIRED)", level=2)

    table = doc.add_table(rows=1, cols=8)
    table.style = "Table Grid"

    hdr = table.rows[0].cells
    hdr[0].text = "Account No"
    hdr[1].text = "Bank"
    hdr[2].text = "IFSC"
    hdr[3].text = "Withdrawn (₹)"
    hdr[4].text = "Txn Count"
    hdr[5].text = "Layers"
    hdr[6].text = "Last Seen"
    hdr[7].text = "Risk"

    for _, r in cashout_df.iterrows():
        row = table.add_row().cells
        row[0].text = str(r["dest_account"])
        row[1].text = r["bank_name"]
        row[2].text = str(r["ifsc"])
        row[3].text = f"₹{round(r['total_withdrawn_amount'],2)}"
        row[4].text = str(r["withdrawal_count"])
        row[5].text = str(r["layers_involved"])
        row[6].text = str(r["last_withdrawal"])
        row[7].text = r["risk_priority"]

    # =====================================================
    # 5. REPEATED DESTINATION ACCOUNTS
    # =====================================================
    doc.add_page_break()
    doc.add_heading("REPEATED DESTINATION ACCOUNTS (MULE INDICATORS)", level=2)

    repeated = (
        df.groupby("dest_account")
        .agg(
            txn_count=("dest_account", "count"),
            disputed_sum=("disputed_amount", "sum")
        )
        .reset_index()
        .sort_values("txn_count", ascending=False)
        .head(20)
    )

    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"

    hdr = table.rows[0].cells
    hdr[0].text = "Account No"
    hdr[1].text = "No. of Transactions"
    hdr[2].text = "Total Disputed Amount (₹)"

    for _, r in repeated.iterrows():
        row = table.add_row().cells
        row[0].text = str(r["dest_account"])
        row[1].text = str(r["txn_count"])
        row[2].text = f"₹{round(r['disputed_sum'],2)}"

    # =====================================================
    # 6. IMMEDIATE ACTION CHECKLIST
    # =====================================================
    doc.add_page_break()
    doc.add_heading("IMMEDIATE ACTION CHECKLIST", level=2)

    actions = [
        "Issue freezing instructions for HIGH risk accounts",
        "Obtain ATM CCTV footage for peak dates",
        "Collect POS terminal & merchant KYC",
        "Seek detailed bank logs for listed IFSCs",
        "Trace beneficiary KYC & device linkage"
    ]

    table = doc.add_table(rows=1, cols=2)
    table.style = "Table Grid"
    table.cell(0, 0).text = "Action"
    table.cell(0, 1).text = "Status"

    for a in actions:
        row = table.add_row().cells
        row[0].text = a
        row[1].text = "PENDING"

    doc.save(output_path)
    print(f"[SUCCESS] Police-grade Word report generated: {output_path}")
