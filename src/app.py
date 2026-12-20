import streamlit as st
import pandas as pd
import requests
from datetime import datetime
import pytz

# Configure Backend URL
BACKEND_URL = "http://localhost:8000"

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
    .stExpander {
        border-radius: 8px !important;
        margin-bottom: 12px !important;
    }
    .download-link {
        display: inline-block;
        padding: 10px 20px;
        background-color: #3b82f6;
        color: white !important;
        border-radius: 6px;
        text-decoration: none;
        font-weight: bold;
        text-align: center;
        margin-top: 10px;
        width: 100%;
        transition: background-color 0.3s;
    }
    .download-link:hover {
        background-color: #2563eb;
    }
    </style>
    """,
    unsafe_allow_html=True
)

st.markdown('<div class="title-gradient">Forensic Fraud Analysis Engine</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle-text">Police-Grade Forensic Analysis & Multi-Layer Transaction Flow Tracker</div>', unsafe_allow_html=True)

# -----------------------------
# Authentication Flow
# -----------------------------
if "token" not in st.session_state:
    st.session_state.token = None
if "analysis_result" not in st.session_state:
    st.session_state.analysis_result = None

if not st.session_state.token:
    st.markdown("### 🔒 Secure Login Required")
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submit = st.form_submit_button("Login")
        
        if submit:
            try:
                resp = requests.post(
                    f"{BACKEND_URL}/api/auth/login", 
                    data={"username": username, "password": password},
                    timeout=30,
                )
                if resp.status_code == 200:
                    st.session_state.token = resp.json()["access_token"]
                    st.session_state.analysis_result = None
                    st.rerun()
                else:
                    st.error("Invalid credentials or server error.")
            except Exception as e:
                st.error(f"Connection error: Could not reach backend at {BACKEND_URL}.")
    st.stop()

# -----------------------------
# Sidebar
# -----------------------------
st.sidebar.markdown("### 👤 Session")
if st.sidebar.button("Logout", type="primary"):
    st.session_state.token = None
    st.session_state.analysis_result = None
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.markdown("### 📥 Input Statement Source")

uploaded_file = st.sidebar.file_uploader(
    "📤 Drag-and-drop your statement file",
    type=["xlsx", "csv"],
    help="Upload an Excel workbook or a CSV file (Max 10MB)."
)

st.sidebar.markdown("---")
st.sidebar.markdown(
    """
    ### 🕵️‍♂️ Core Features
    - **Multi-Sheet Normalizer**: Dynamic scanning and detection.
    - **Forensic Classifier**: Auto-classification of cashouts.
    - **Layer-wise Tracker**: Traces layered fund flow progression.
    - **Actionable Suspect Profiling**: High-risk beneficiary detection.
    - **Interactive Flow Visualizer**: Fully interactive DiGraph.
    - **Police Word Export**: Instantly builds a standard Investigation Lead document.
    """
)

# -----------------------------
# Core Pipeline Processing Logic
# -----------------------------
if uploaded_file is not None and st.sidebar.button("Run Analysis", type="primary"):
    # Validate file size locally before sending
    if uploaded_file.size > 10 * 1024 * 1024:
        st.error("❌ File exceeds maximum size limit (10MB).")
        st.stop()

    with st.spinner("🔍 Transmitting securely to Analysis Backend..."):
        headers = {"Authorization": f"Bearer {st.session_state.token}"}
        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
        
        try:
            resp = requests.post(f"{BACKEND_URL}/api/analysis/process", headers=headers, files=files, timeout=300)
        except Exception as e:
            st.error("❌ Connection error: Could not reach backend.")
            st.stop()
            
        if resp.status_code == 401 or resp.status_code == 403:
            st.session_state.token = None
            st.warning("⚠️ Session expired / unauthorized. Please login again.")
            st.rerun()
        elif resp.status_code == 429:
            st.error("⏳ Too many requests – please wait and try again.")
            st.stop()
        elif resp.status_code == 503:
            st.error("⚠️ Artifact storage is currently unavailable. Please try again later.")
            st.stop()
        elif resp.status_code != 200:
            err_detail = resp.json().get("detail", "Unknown error")
            st.error(f"❌ Backend rejected the request: {err_detail}")
            st.stop()
            
        st.session_state.analysis_result = resp.json()
        st.success("🎉 Pipeline executed securely on backend!")

if st.session_state.analysis_result:
    result = st.session_state.analysis_result
    
    # Check for expired URLs
    expires_at_str = result.get("expires_at")
    if expires_at_str:
        expires_at = datetime.fromisoformat(expires_at_str.replace("Z", "+00:00"))
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=pytz.utc)
        if datetime.now(pytz.utc) >= expires_at:
            with st.spinner("🔄 Artifact URLs expired. Requesting fresh secure links..."):
                headers = {"Authorization": f"Bearer {st.session_state.token}"}
                refresh_resp = requests.get(f"{BACKEND_URL}/api/analysis/{result['job_id']}/refresh-urls", headers=headers, timeout=30)
                
                if refresh_resp.status_code == 200:
                    fresh_urls = refresh_resp.json()
                    result.update(fresh_urls)
                    st.session_state.analysis_result = result
                elif refresh_resp.status_code in [401, 403]:
                    st.error("❌ You are not authorized to refresh these artifacts. Please run a new analysis.")
                    st.stop()
                elif refresh_resp.status_code == 404:
                    st.error("❌ The original job could not be found on the server. Please run a new analysis.")
                    st.stop()
                elif refresh_resp.status_code == 503:
                    st.error("⚠️ Artifact storage is currently unavailable. Please try again later.")
                    st.stop()
                else:
                    st.error("❌ Failed to refresh artifact URLs. Please run a new analysis.")
                    st.stop()
    
    # Parse Data
    total_traced = result.get("total_traced", 0.0)
    total_disputed = result.get("total_disputed", 0.0)
    suspect_count = result.get("suspect_count", 0)
    cashout_count = result.get("cashout_count", 0)
    
    narrative = result.get("narrative", "")
    sheet_log = result.get("sheet_log", [])
    integrated_leads = result.get("integrated_leads", [])
    
    suspects_df = pd.DataFrame(result.get("suspect_accounts", []))
    cashout_df = pd.DataFrame(result.get("cashout_accounts", []))
    
    # URLs
    flow_graph_html_url = result.get("flow_network_html_url", "")
    word_report_docx_url = result.get("word_report_docx_url", "")
    cashout_csv_url = result.get("cashout_csv_url", "")
    suspects_csv_url = result.get("suspects_csv_url", "")

    # -----------------------------
    # Render Dashboard Tabs
    # -----------------------------
    
    m_col1, m_col2, m_col3, m_col4 = st.columns(4)
    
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
    
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📋 Executive Summary", 
        "⚠️ Forensic Leads", 
        "🎯 Actionable Targets", 
        "🕸️ Flow Network", 
        "📄 Export Reports"
    ])
    
    with tab1:
        st.markdown("### 🏛️ Case File & Investigation Narrative")
        st.markdown(f'<div class="narrative-box">{narrative.replace("₹", "INR ")}</div>', unsafe_allow_html=True)
        with st.expander("📂 View Backend Processing Logs"):
            for log in sheet_log:
                st.markdown(log)

    with tab2:
        st.markdown("### ⚠️ Time-Window Forensic Leads")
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

    with tab3:
        col_t1, col_t2 = st.columns(2)
        with col_t1:
            st.markdown("### 🚨 Confirmed Cash-Out Accounts")
            if cashout_df.empty:
                st.info("No cash-out endpoints were detected.")
            else:
                st.dataframe(
                    cashout_df.style.highlight_max(axis=0, subset=["total_withdrawn_amount"], color="rgba(239, 68, 68, 0.2)"), 
                    use_container_width=True
                )
        with col_t2:
            st.markdown("### 👤 Identified Suspect / Beneficiary Accounts")
            if suspects_df.empty:
                st.info("No suspect beneficiary accounts were highlighted.")
            else:
                st.dataframe(
                    suspects_df.style.highlight_max(axis=0, subset=["total_withdrawals"], color="rgba(251, 191, 36, 0.2)"), 
                    use_container_width=True
                )

    with tab4:
        st.markdown("### 🕸️ Interactive Transaction Flow Network")
        if flow_graph_html_url:
            st.components.v1.iframe(src=flow_graph_html_url, height=750, scrolling=True)
        else:
            st.warning("⚠️ Flow graph visualization URL is missing or unavailable.")

    with tab5:
        st.markdown("### 📄 Forensic Reports Export Center")
        st.markdown("Directly download artifacts from our secure private artifact store.")
        
        col_d1, col_d2, col_d3 = st.columns(3)
        
        with col_d1:
            if word_report_docx_url:
                st.markdown(f'<a href="{word_report_docx_url}" target="_blank" class="download-link">📥 Download Police-Grade Word Report (DOCX)</a>', unsafe_allow_html=True)
            else:
                st.warning("⚠️ Word report file was not generated.")
        
        with col_d2:
            if cashout_csv_url:
                st.markdown(f'<a href="{cashout_csv_url}" target="_blank" class="download-link">📥 Export Cash-Out Targets (CSV)</a>', unsafe_allow_html=True)
        
        with col_d3:
            if suspects_csv_url:
                st.markdown(f'<a href="{suspects_csv_url}" target="_blank" class="download-link">📥 Export Suspect Beneficiaries (CSV)</a>', unsafe_allow_html=True)

else:
    if uploaded_file is None:
        st.info("👈 Please upload a bank statement workbook or choose an existing Excel statement from the sidebar to begin analysis!")
        st.markdown("### 📂 Quick Start Guide")
        st.markdown(
            """
            1. **Drop your statement file** (`.xlsx` or `.csv`) into the sidebar uploader.
            2. **Click Run Analysis** to securely route the data to the backend API where classification and tracing occurs.
            3. The UI will retrieve short-lived pre-signed URLs to interact with the output artifacts directly from the private Object Store.
            """
        )
