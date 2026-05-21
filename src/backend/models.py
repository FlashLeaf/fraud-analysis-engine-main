from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from src.backend.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="investigator", nullable=False)

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    user_id = Column(Integer, nullable=True)
    action = Column(String, nullable=False)
    endpoint = Column(String, nullable=False)
    ip_address = Column(String, nullable=True)
    status_code = Column(Integer, nullable=False)

class AnalysisJob(Base):
    __tablename__ = "analysis_jobs"

    id = Column(String, primary_key=True, index=True) # UUID string
    user_id = Column(Integer, index=True, nullable=False)
    original_filename = Column(String, nullable=False)
    status = Column(String, nullable=False, default="pending") # pending, completed, failed
    artifact_bucket = Column(String, nullable=False)
    artifact_prefix = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True))
