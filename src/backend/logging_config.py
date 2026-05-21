import logging
import json
from datetime import datetime

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_record = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "name": record.name
        }
        if hasattr(record, "request_id"):
            log_record["request_id"] = record.request_id
        if hasattr(record, "user_id"):
            log_record["user_id"] = record.user_id
        
        # Avoid logging sensitive fields
        if hasattr(record, "extra_info"):
            # strip passwords/tokens if accidentally passed
            safe_extra = {k: v for k, v in record.extra_info.items() if "password" not in k.lower() and "token" not in k.lower()}
            log_record.update(safe_extra)
            
        return json.dumps(log_record)

def setup_logging():
    logger = logging.getLogger("fraud_backend")
    logger.setLevel(logging.INFO)
    
    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())
    
    # Remove existing handlers
    if logger.hasHandlers():
        logger.handlers.clear()
        
    logger.addHandler(handler)
    return logger

logger = setup_logging()
