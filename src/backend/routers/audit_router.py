from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from src.backend.database import get_db
from src.backend.models import AuditLog, User
from src.backend.schemas import AuditLogOut
from src.backend.auth import require_role

router = APIRouter(prefix="/api", tags=["audit"])

@router.post("/audit-logs", response_model=list[AuditLogOut])
async def get_audit_logs(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    """
    Only admins can access this endpoint to view audit logs.
    """
    result = await db.execute(select(AuditLog).order_by(AuditLog.timestamp.desc()).limit(100))
    logs = result.scalars().all()
    return logs
