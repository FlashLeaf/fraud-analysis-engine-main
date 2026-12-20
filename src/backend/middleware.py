from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
import uuid
import time
import jwt
from jwt import InvalidTokenError as JWTError
from src.backend.config import settings
from src.backend.logging_config import logger

class AuditLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        request_id = str(uuid.uuid4())
        
        # Determine IP
        ip_address = request.client.host if request.client else "unknown"
        
        # Fast extraction of user_id from token header for logging purposes
        user_id = "anonymous"
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
            try:
                # Verify the signature before trusting the username, so a forged
                # token cannot write someone else's name into the audit log.
                payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.ALGORITHM])
                user_id = payload.get("sub", "anonymous")
            except JWTError:
                user_id = "invalid_token"

        # Log request start
        logger.info("Incoming Request", extra={"extra_info": {
            "method": request.method,
            "url": str(request.url.path),
            "ip_address": ip_address,
            "request_id": request_id,
            "user_id": user_id
        }})
        
        try:
            response = await call_next(request)
            status_code = response.status_code
        except Exception as e:
            status_code = 500
            raise e
        finally:
            process_time = time.time() - start_time
            
            event_type = "success"
            if status_code == 401:
                event_type = "auth_failure"
            elif status_code == 403:
                event_type = "forbidden"
            elif status_code == 413:
                event_type = "payload_too_large"
            elif status_code == 429:
                event_type = "rate_limit_exceeded"
            elif status_code >= 500:
                event_type = "server_error"
            elif status_code >= 400:
                event_type = "client_error"
            
            # Log request end with structured fields
            logger.info("Request Completed", extra={"extra_info": {
                "event_type": event_type,
                "method": request.method,
                "url": str(request.url.path),
                "status_code": status_code,
                "process_time": process_time,
                "request_id": request_id,
                "ip_address": ip_address,
                "user_id": user_id
            }})
            
            if 'response' in locals():
                response.headers["X-Request-ID"] = request_id
                return response
