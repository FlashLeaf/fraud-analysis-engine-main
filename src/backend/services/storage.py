import boto3
from botocore.exceptions import ClientError
from src.backend.config import settings
from src.backend.logging_config import logger

class StorageUnavailable(Exception):
    """The artifact store (S3/MinIO) could not be reached or refused the request."""


def get_s3_client():
    return boto3.client(
        's3',
        endpoint_url=settings.S3_ENDPOINT,
        aws_access_key_id=settings.S3_ACCESS_KEY,
        aws_secret_access_key=settings.S3_SECRET_KEY,
        region_name=settings.S3_REGION
    )

def upload_artifact(file_bytes: bytes, object_key: str, content_type: str = "application/octet-stream"):
    """Uploads an artifact to the configured S3/MinIO bucket."""
    s3 = get_s3_client()
    try:
        s3.put_object(
            Bucket=settings.S3_BUCKET_NAME,
            Key=object_key,
            Body=file_bytes,
            ContentType=content_type
        )
    except Exception as e:
        logger.error("Failed to upload artifact", extra={"extra_info": {"event_type": "object_store_unavailable", "error": str(e)}})
        raise StorageUnavailable(str(e)) from e

def generate_presigned_url(object_key: str) -> str:
    """Generates a short-lived pre-signed URL for downloading an artifact."""
    s3 = get_s3_client()
    try:
        url = s3.generate_presigned_url(
            'get_object',
            Params={'Bucket': settings.S3_BUCKET_NAME, 'Key': object_key},
            ExpiresIn=settings.URL_EXPIRATION_SECONDS
        )
        # Ensure the URL is accessible from the host browser instead of the internal docker network
        if "minio:9000" in url:
            url = url.replace("minio:9000", "localhost:9000")
        return url
    except Exception as e:
        logger.error("Failed to generate presigned URL", extra={"extra_info": {"event_type": "object_store_unavailable", "error": str(e)}})
        raise StorageUnavailable(str(e)) from e
