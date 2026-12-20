import os
import uuid
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from src.backend.database import get_db
from src.backend.auth import get_current_user
from src.backend.models import User, AnalysisJob
from src.backend.schemas import AnalysisResultOut, AnalysisUrlsOut
from src.backend.services.analysis import process_fraud_analysis
from src.backend.services.storage import upload_artifact, generate_presigned_url, StorageUnavailable
from src.backend.limiter import limiter
from src.backend.config import settings
from src.backend.logging_config import logger

router = APIRouter(prefix="/api/analysis", tags=["analysis"])

@router.post("/process", response_model=AnalysisResultOut)
@limiter.limit("5/minute")
async def process_analysis(
    request: Request,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Process an uploaded Excel or CSV statement to trace fraud flows.
    Requires authentication. Rate limited to 5 requests per minute.
    """
    # Validate extension
    allowed_extensions = [".csv", ".xlsx"]
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in allowed_extensions:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only .csv and .xlsx files are supported.")
        
    # Validate size by reading the file
    MAX_BYTES = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    content = await file.read()
    if len(content) > MAX_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, 
            detail=f"File exceeds the maximum allowed size of {settings.MAX_FILE_SIZE_MB}MB."
        )
        
    job_id = str(uuid.uuid4())
    prefix = f"jobs/{current_user.id}/{job_id}/"
    expires_at = datetime.utcnow() + timedelta(seconds=settings.URL_EXPIRATION_SECONDS)
    
    # Create Analysis Job entry
    new_job = AnalysisJob(
        id=job_id,
        user_id=current_user.id,
        original_filename=file.filename,
        status="pending",
        artifact_bucket=settings.S3_BUCKET_NAME,
        artifact_prefix=prefix,
        expires_at=expires_at
    )
    db.add(new_job)
    await db.commit()
    await db.refresh(new_job)
    
    logger.info("Artifact Job Created", extra={"extra_info": {
        "event_type": "artifact_job_created",
        "job_id": job_id,
        "user_id": current_user.id
    }})
        
    # Write to temp file for processing
    os.makedirs("outputs", exist_ok=True)
    temp_path = os.path.join("outputs", f"temp_{job_id}_{file.filename}")
    with open(temp_path, "wb") as f:
        f.write(content)
        
    try:
        # Run heavy analysis
        result_paths = process_fraud_analysis(temp_path)
        
        # Upload artifacts to S3
        artifacts = {
            "flow_network_html": (result_paths["flow_network_html_path"], "text/html"),
            "word_report_docx": (result_paths["word_report_docx_path"], "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
            "cashout_csv": (result_paths["cashout_csv_path"], "text/csv"),
            "suspects_csv": (result_paths["suspects_csv_path"], "text/csv")
        }
        
        urls = {}
        for key, (path, content_type) in artifacts.items():
            if os.path.exists(path) and os.path.getsize(path) > 0:
                with open(path, "rb") as f:
                    file_bytes = f.read()
                object_key = f"{prefix}{os.path.basename(path)}"
                upload_artifact(file_bytes, object_key, content_type)
                url = generate_presigned_url(object_key)
                urls[key] = url
                
                logger.info("Artifact URL Generated", extra={"extra_info": {
                    "event_type": "artifact_url_generated",
                    "job_id": job_id,
                    "user_id": current_user.id,
                    "object_key": object_key
                }})
            else:
                urls[key] = ""
                
        # Update job status
        new_job.status = "completed"
        await db.commit()
        
        # Build response
        response_data = {
            "job_id": job_id,
            "total_traced": result_paths["total_traced"],
            "total_disputed": result_paths["total_disputed"],
            "suspect_count": result_paths["suspect_count"],
            "cashout_count": result_paths["cashout_count"],
            "narrative": result_paths["narrative"],
            "sheet_log": result_paths["sheet_log"],
            "integrated_leads": result_paths["integrated_leads"],
            "suspect_accounts": result_paths["suspect_accounts"],
            "cashout_accounts": result_paths["cashout_accounts"],
            "flow_network_html_url": urls.get("flow_network_html", ""),
            "word_report_docx_url": urls.get("word_report_docx", ""),
            "cashout_csv_url": urls.get("cashout_csv", ""),
            "suspects_csv_url": urls.get("suspects_csv", ""),
            "expires_at": expires_at
        }
        
        return response_data
        
    except ValueError as e:
        new_job.status = "failed"
        await db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        new_job.status = "failed"
        await db.commit()
        # Match on the exception type: the old check searched the message text
        # for "ConnectionError", which a real connection error never contains.
        if isinstance(e, (StorageUnavailable, ConnectionError)):
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Artifact storage is currently unavailable. Please try again later.")
        
        # Avoid leaking tracebacks directly, log them properly
        logger.error(f"Analysis failed: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="An error occurred during fraud analysis.")
    finally:
        # Clean up the temporary file
        if os.path.exists(temp_path):
            os.remove(temp_path)
        for path, _ in artifacts.values() if 'artifacts' in locals() else []:
            if os.path.exists(path):
                os.remove(path)

@router.get("/{job_id}/refresh-urls", response_model=AnalysisUrlsOut)
async def refresh_urls(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Refresh expired pre-signed URLs for a completed analysis job.
    Requires ownership of the job.
    """
    result = await db.execute(select(AnalysisJob).where(AnalysisJob.id == job_id))
    job = result.scalars().first()
    
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis job not found.")
        
    if job.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not have permission to access this job.")
        
    if job.status != "completed":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Job is not completed. Current status: {job.status}")
        
    expires_at = datetime.utcnow() + timedelta(seconds=settings.URL_EXPIRATION_SECONDS)
    
    try:
        # Reconstruct object keys from prefix
        artifacts = {
            "flow_network_html": f"{job.artifact_prefix}transaction_flow.html",
            "word_report_docx": f"{job.artifact_prefix}Fraud_Investigation_Report_POLICE.docx",
            "cashout_csv": f"{job.artifact_prefix}cashout_accounts.csv",
            "suspects_csv": f"{job.artifact_prefix}suspect_accounts.csv"
        }
        
        urls = {}
        for key, object_key in artifacts.items():
            url = generate_presigned_url(object_key)
            urls[key] = url
            
            logger.info("Artifact URL Regenerated", extra={"extra_info": {
                "event_type": "artifact_url_generated",
                "job_id": job_id,
                "user_id": current_user.id,
                "object_key": object_key
            }})
            
        # Update expires_at
        job.expires_at = expires_at
        await db.commit()
        
        return {
            "job_id": job.id,
            "flow_network_html_url": urls["flow_network_html"],
            "word_report_docx_url": urls["word_report_docx"],
            "cashout_csv_url": urls["cashout_csv"],
            "suspects_csv_url": urls["suspects_csv"],
            "expires_at": expires_at
        }
    except Exception as e:
        # Match on the exception type: the old check searched the message text
        # for "ConnectionError", which a real connection error never contains.
        if isinstance(e, (StorageUnavailable, ConnectionError)):
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Artifact storage is currently unavailable.")
        logger.error(f"Failed to refresh URLs: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to refresh artifact URLs.")
