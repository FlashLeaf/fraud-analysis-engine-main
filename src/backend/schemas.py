from pydantic import BaseModel, EmailStr
from typing import Optional, Any
from datetime import datetime

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    # No role field: self-registration always creates an investigator.
    # Any "role" sent by the client is ignored.

class UserOut(BaseModel):
    id: int
    username: str
    email: str
    role: str

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[str] = None

class AuditLogOut(BaseModel):
    id: int
    timestamp: datetime
    user_id: Optional[int]
    action: str
    endpoint: str
    ip_address: Optional[str]
    status_code: int

    class Config:
        from_attributes = True

class LeadOut(BaseModel):
    time_window: str
    total_transactions: int
    total_amount: float
    disputed_amount: float
    layers_involved: Any
    top_banks: Any
    top_ifscs: Any
    exit_channels: Any
    why_important: str
    recommended_action: str

class SuspectOut(BaseModel):
    dest_account: str
    bank_name: Any
    ifsc: Any
    total_withdrawals: float
    withdrawal_count: int
    layers_involved: Any
    first_seen: Any
    last_seen: Any
    low_value_txns: int
    risk_score: Any

class CashoutOut(BaseModel):
    dest_account: str
    bank_name: Any
    ifsc: Any
    withdrawal_methods: Any
    total_withdrawn_amount: float
    withdrawal_count: int
    layers_involved: Any
    first_withdrawal: Any
    last_withdrawal: Any
    risk_priority: Any

class AnalysisResultOut(BaseModel):
    total_traced: float
    total_disputed: float
    suspect_count: int
    cashout_count: int
    narrative: str
    sheet_log: list[str]
    integrated_leads: list[LeadOut]
    suspect_accounts: list[SuspectOut]
    cashout_accounts: list[CashoutOut]
    job_id: str
    flow_network_html_url: str
    word_report_docx_url: str
    cashout_csv_url: str
    suspects_csv_url: str
    expires_at: datetime

class AnalysisUrlsOut(BaseModel):
    job_id: str
    flow_network_html_url: str
    word_report_docx_url: str
    cashout_csv_url: str
    suspects_csv_url: str
    expires_at: datetime

