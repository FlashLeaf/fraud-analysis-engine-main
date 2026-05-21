import streamlit as st
import pandas as pd
import numpy as np
import os
import sys
import shutil

# Guarantee that local modules in src/ are importable regardless of start directory
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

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
from graph_builder import build_transaction_flow_graph
from exporter_word import export_word_report

# Page configuration
st.set_page_config(
    page_title="Forensic Fraud Analysis Engine",
    page_icon="🕵️‍♂️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Dark/Glassmorphism-inspired Premium CSS Injection
st.markdown(
    """
    <style>
    /* Styling for the App title */
    .title-gradient {
        background: linear-gradient(135deg, #38bdf8 0%, #818cf8 50%, #c084fc 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 3rem;
        font-weight: 800;
        margin-bottom: 5px;
    }
    .subtitle-text {
        color: #94a3b8;
        font-size: 1.2rem;
        margin-bottom: 25px;
        font-weight: 400;
    }
    
    /* Metrics display card style */
    .metric-card {
        background: rgba(30, 41, 59, 0.7);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 20px;
        text-align: center;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
    }
    .metric-value {
        font-size: 1.85rem;
        font-weight: 700;
        color: #f1f5f9;
        margin: 5px 0;
    }
    .metric-label {
        font-size: 0.85rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #94a3b8;
        font-weight: 600;
    }
    
    /* Preformatted console-like Narrative box */
    .narrative-box {
        background: #0f172a;
        color: #38bdf8;
        font-family: 'Courier New', Courier, monospace;
        padding: 20px;
        border-radius: 12px;
        border-left: 6px solid #6366f1;
        overflow-x: auto;
        white-space: pre-wrap;
        line-height: 1.5;
        box-shadow: inset 0 2px 4px 0 rgba(0, 0, 0, 0.3);
    }
    
    /* Expanders styling */
    .stExpander {
        border-radius: 8px !important;
        margin-bottom: 12px !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# Setup dashboard header
st.markdown('<div class="title-gradient">Forensic Fraud Analysis Engine</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle-text">Police-Grade Forensic Analysis & Multi-Layer Transaction Flow Tracker</div>', unsafe_allow_html=True)

# -----------------------------
# Sidebar: Setup Uploads / Controls
# -----------------------------
st.sidebar.markdown("### 📥 Input Statement Source")

# Check for files already in data/ directory
existing_files = []
if os.path.exists("data"):
    existing_files = [f for f in os.listdir("data") if f.endswith((".xlsx", ".csv")) and f != ".gitkeep"]

selected_existing = "None"
if existing_files:
    selected_existing = st.sidebar.selectbox(
        "📂 Choose from local statements",
        ["None"] + existing_files,
        help="Select any statement placed in the data/ folder."
    )

uploaded_file = st.sidebar.file_uploader(
    "📤 Or drag-and-drop a new statement file",
    type=["xlsx", "csv"],
    help="Upload an Excel workbook or a CSV file."
)

st.sidebar.markdown("---")
st.sidebar.markdown(
    """
    ### 🕵️‍♂️ Core Features
    - **Multi-Sheet Normalizer**: Dynamic scanning and detection of transaction sheets inside Excel.
    - **Forensic Classifier**: Auto-classification of cashout channels (ATM, POS, AEPS, UPI).
    - **Layer-wise Tracker**: Traces layered fund flow progression.
    - **Actionable Suspect Profiling**: High-risk beneficiary detection.
    - **Interactive Flow Visualizer**: Fully interactive DiGraph showing network progression.
    - **Police Word Export**: Instantly builds a standard Investigation Lead document.
    """
)

# -----------------------------
# Core Pipeline Processing Logic
# -----------------------------
data_path = None

if uploaded_file is not None:
    # Save the uploaded file to a temporary directory in outputs
    os.makedirs("outputs", exist_ok=True)
    data_path = os.path.join("outputs", uploaded_file.name)
    with open(data_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
elif selected_existing != "None":
    data_path = os.path.join("data", selected_existing)

if data_path:
    with st.spinner("🔍 Executing high-speed forensic pipeline..."):
        try:
            loaded_data = load_file(data_path)
            
            # Keep tracks of sheet operations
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
                    st.error("No valid transaction sheets were detected in this Excel workbook.")
                    st.stop()
                
                df = pd.concat(valid_sheets, ignore_index=True)
            else:
                df = normalize_columns(loaded_data)
                df = clean_data(df)
                validate_input(df)
                sheet_log.append(f"✅ Successfully loaded flat file statement: parsed {len(df)} records.")
            
            # Apply tags & calculate indices
            df = apply_classification(df)
            summary = layer_wise_summary(df)
            integrated_leads = generate_integrated_leads(df)
            narrative = generate_executive_narrative(summary, integrated_leads)
            suspects_df = identify_suspect_accounts(df)
            cashout_df = extract_cashout_accounts(df)
            
            # Build flow graph and docx exports
            os.makedirs("outputs", exist_ok=True)
            build_transaction_flow_graph(df, output_file="outputs/transaction_flow.html")
            export_word_report(summary, integrated_leads, suspects_df, cashout_df, df)
            
            st.success("🎉 Pipeline executed successfully!")
            
        except Exception as err:
            st.error(f"❌ Pipeline crashed during execution. Please review the error details:")
            st.exception(err)
            st.stop()

    # -----------------------------
    # Render Dashboard Tabs
    # -----------------------------
    
    # High-level Metrics Cards Row
    m_col1, m_col2, m_col3, m_col4 = st.columns(4)
    
    total_traced = df["amount"].sum() if "amount" in df.columns else 0.0
    total_disputed = df["disputed_amount"].sum() if "disputed_amount" in df.columns else 0.0
    suspect_count = len(suspects_df) if not suspects_df.empty else 0
    cashout_count = len(cashout_df) if not cashout_df.empty else 0
    
    with m_col1:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">💰 Total Traced Volume</div>
                <div class="metric-value" style="color: #38bdf8;">INR {total_traced:,.2f}</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with m_col2:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">🚨 Total Fraud Disputed</div>
                <div class="metric-value" style="color: #ef4444;">INR {total_disputed:,.2f}</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with m_col3:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">👤 Suspect Accounts</div>
                <div class="metric-value" style="color: #fbbf24;">{suspect_count} Identifiers</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with m_col4:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-label">⚡ Actionable Cash-outs</div>
                <div class="metric-value" style="color: #34d399;">{cashout_count} Accounts</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown("<br>", unsafe_allow_html=True)
    
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📋 Executive Summary", 
        "⚠️ Forensic Leads", 
        "🎯 Actionable Targets", 
        "🕸️ Flow Network", 
        "🔍 Classification Audit", 
        "📄 Export Reports"
    ])
    
    # -----------------------------
    # Tab 1: Executive Summary
    # -----------------------------
    with tab1:
        st.markdown("### 🏛️ Case File & Investigation Narrative")
        st.markdown("This timeline and audit report represents an integrated flow assessment tracing layered and consolidated funds.")
        
        # Display the Executive Narrative in a beautiful code-block or console container
        st.markdown(
            f'<div class="narrative-box">{narrative.replace("₹", "INR ")}</div>', 
            unsafe_allow_html=True
        )
        
        # Display workbook sheets load logs
        with st.expander("📂 View Workbook Loading Logs (Sheet Validation Details)"):
            for log in sheet_log:
                st.markdown(log)

    # -----------------------------
    # Tab 2: Forensic Leads
    # -----------------------------
    with tab2:
        st.markdown("### ⚠️ Time-Window Forensic Leads")
        st.markdown("Highly suspicious transaction patterns clustered in short time-frames representing consolidated layering or rapid physical cash-outs.")
        
        if not integrated_leads:
            st.info("No suspicious integrated forensic leads were clustered.")
        else:
            for idx, lead in enumerate(integrated_leads):
                lead_title = f"🔴 LEAD #{idx+1} | Time-Window: {lead['time_window']} (Disputed Amount: INR {lead['disputed_amount']:,.2f})"
                with st.expander(lead_title, expanded=(idx==0)):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown(f"**Total Transactions:** {lead['total_transactions']}")
                        st.markdown(f"**Traced Amount:** INR {lead['total_amount']:,.2f}")
                        st.markdown(f"**Disputed Amount:** INR {lead['disputed_amount']:,.2f}")
                        st.markdown(f"**Layers Involved:** {lead['layers_involved']}")
                    with col2:
                        st.markdown(f"**Top Recipient Banks:** `{lead['top_banks']}`")
                        st.markdown(f"**Top Recipient IFSCs:** `{lead['top_ifscs']}`")
                        st.markdown(f"**Exit Channels Used:** `{lead['exit_channels']}`")
                    
                    st.markdown("---")
                    st.markdown(f"**🔍 Forensic Relevance Analysis:**\n> {lead['why_important']}")
                    st.markdown(f"**👮 Action Plan for Investigators:**\n> ⚠️ *{lead['recommended_action']}*")

    # -----------------------------
    # Tab 3: Actionable Targets
    # -----------------------------
    with tab3:
        col_t1, col_t2 = st.columns(2)
        
        with col_t1:
            st.markdown("### 🚨 Confirmed Cash-Out Accounts")
            st.markdown("Accounts that directly converted disputed electronic funds into physical cash via ATM, POS, or AEPS withdrawals.")
            if cashout_df.empty:
                st.info("No cash-out endpoints were detected in this workbook.")
            else:
                # Add filters
                search_cashout = st.text_input("🔍 Search Cash-Out account number...", key="search_cashout")
                temp_c_df = cashout_df.copy()
                if search_cashout:
                    temp_c_df = temp_c_df[temp_c_df["dest_account"].astype(str).str.contains(search_cashout)]
                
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
                st.dataframe(
                    temp_c_df[display_cols].style.highlight_max(axis=0, subset=["total_withdrawn_amount"], color="rgba(239, 68, 68, 0.2)"), 
                    use_container_width=True
                )
        
        with col_t2:
            st.markdown("### 👤 Identified Suspect / Beneficiary Accounts")
            st.markdown("Accounts acting as layer-receivers, showing repetitive arrivals of disputed transfers across intermediate layers.")
            if suspects_df.empty:
                st.info("No suspect beneficiary accounts were highlighted.")
            else:
                search_suspects = st.text_input("🔍 Search Suspect account number...", key="search_suspects")
                temp_s_df = suspects_df.copy()
                if search_suspects:
                    temp_s_df = temp_s_df[temp_s_df["dest_account"].astype(str).str.contains(search_suspects)]
                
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
                st.dataframe(
                    temp_s_df[display_columns].style.highlight_max(axis=0, subset=["total_withdrawals"], color="rgba(251, 191, 36, 0.2)"), 
                    use_container_width=True
                )

    # -----------------------------
    # Tab 4: Flow Network
    # -----------------------------
    with tab4:
        st.markdown("### 🕸️ Interactive Transaction Flow Network (Disputed Amount)")
        st.markdown("Drag nodes to organize them. Hover over nodes to see frequency counts. Hover over edges to view disputed fund flow volumes.")
        
        flow_graph_path = "outputs/transaction_flow.html"
        if os.path.exists(flow_graph_path):
            with open(flow_graph_path, "r", encoding="utf-8") as f:
                graph_html = f.read()
            st.components.v1.html(graph_html, height=750, scrolling=True)
        else:
            st.warning("⚠️ Flow graph visualization HTML is missing. Please review the pipeline logs.")

    # -----------------------------
    # Tab 5: Classification Audit
    # -----------------------------
    with tab5:
        st.markdown("### 🔍 Classification Audit & Distribution")
        st.markdown("Audit how the engine's text classifier categorized the raw transaction remarks.")
        
        col_c1, col_c2 = st.columns([1, 2])
        with col_c1:
            st.markdown("#### Tag Distribution Breakdown")
            if "txn_tags" in df.columns:
                tag_counts = df["txn_tags"].value_counts().reset_index()
                tag_counts.columns = ["Forensic Tag", "Transaction Count"]
                st.bar_chart(tag_counts.set_index("Forensic Tag"), color="#6366f1")
            else:
                st.info("No transaction tags found.")
        
        with col_c2:
            st.markdown("#### Random Classifier Audit Sample")
            # Pull a deterministic sample size 20 to review remarks vs. mapped tags
            sample_df = df.sample(min(20, len(df)), random_state=42)
            audit_cols = ["remarks", "txn_tags", "low_value_txn"]
            if all(c in df.columns for c in audit_cols):
                st.dataframe(sample_df[audit_cols], use_container_width=True)
            else:
                st.dataframe(sample_df[["remarks"]], use_container_width=True)

    # -----------------------------
    # Tab 6: Export Reports
    # -----------------------------
    with tab6:
        st.markdown("### 📄 Forensic Reports Export Center")
        st.markdown("Download official formats ready to be forwarded to financial investigation units or cybercrime police cells.")
        
        report_docx_path = "outputs/Fraud_Investigation_Report_POLICE.docx"
        
        col_d1, col_d2, col_d3 = st.columns(3)
        
        with col_d1:
            if os.path.exists(report_docx_path):
                with open(report_docx_path, "rb") as f:
                    doc_bytes = f.read()
                st.download_button(
                    label="📥 Download Police-Grade Word Report (DOCX)",
                    data=doc_bytes,
                    file_name="Fraud_Investigation_Report_POLICE.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True
                )
            else:
                st.warning("⚠️ Word report file was not generated.")
        
        with col_d2:
            if not cashout_df.empty:
                cash_csv = cashout_df.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="📥 Export Cash-Out Targets (CSV)",
                    data=cash_csv,
                    file_name="Confirmed_CashOut_Accounts.csv",
                    mime="text/csv",
                    use_container_width=True
                )
        
        with col_d3:
            if not suspects_df.empty:
                susp_csv = suspects_df.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="📥 Export Suspect Beneficiaries (CSV)",
                    data=susp_csv,
                    file_name="Identified_Suspect_Accounts.csv",
                    mime="text/csv",
                    use_container_width=True
                )

else:
    # Instructions to start
    st.info("👈 Please upload a bank statement workbook or choose an existing Excel statement from the sidebar to begin analysis!")
    
    st.markdown("### 📂 Quick Start Guide")
    st.markdown(
        """
        1. **Drop your statement file** (`.xlsx` or `.csv`) into the sidebar uploader.
        2. The engine will instantly run high-performance classification, layering summaries, flow-graph builders, and report exporters.
        3. Navigate the tabs to review the executive narration, trace timeline-specific leads, click the interactive flow network, and export official Word reports.
        """
    )
