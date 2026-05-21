from fastapi import FastAPI, Request
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import logging

from src.backend.database import engine, Base
from src.backend.routers import auth_router, audit_router, analysis_router, health_router
from src.backend.middleware import AuditLoggingMiddleware
from src.backend.logging_config import logger
from src.backend.config import settings

from src.backend.limiter import limiter

app = FastAPI(title="Fraud Analysis Engine - Security API")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Add CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

# Add Middleware
app.add_middleware(AuditLoggingMiddleware)

# Include Routers
app.include_router(auth_router.router)
app.include_router(audit_router.router)
app.include_router(analysis_router.router)
app.include_router(health_router.router)

# Apply Rate Limit to auth endpoints globally from main (slowapi prefers decorators on endpoints,

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from src.backend.models import User
from src.backend.auth import get_password_hash

@app.on_event("startup")
async def startup():
    logger.info("Starting up FastAPI Security API")
    # Tables are now managed by Alembic migrations in production/staging.
    # We no longer run Base.metadata.create_all automatically here.
        
    # Create default admin user if none exists
    from src.backend.database import AsyncSessionLocal
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(User).where(User.username == settings.ADMIN_USERNAME))
        admin_user = result.scalars().first()
        if not admin_user:
            logger.info("Creating default admin user from config.")
            hashed_pwd = get_password_hash(settings.ADMIN_PASSWORD)
            new_admin = User(
                username=settings.ADMIN_USERNAME,
                email="admin@example.com",
                hashed_password=hashed_pwd,
                role="admin"
            )
            session.add(new_admin)
            await session.commit()

@app.on_event("shutdown")
async def shutdown():
    logger.info("Shutting down FastAPI Security API")
    await engine.dispose()
