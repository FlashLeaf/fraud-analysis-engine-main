from pydantic import Field
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite+aiosqlite:///./test.db"
    # No defaults for secrets: the app refuses to start until they are set in
    # the environment or .env. Generate one with: python -c "import secrets; print(secrets.token_hex(32))"
    JWT_SECRET_KEY: str = Field(min_length=32)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = Field(min_length=12)
    FRONTEND_URL: str = "http://localhost:8501"
    MAX_FILE_SIZE_MB: int = 10
    
    # Phase 4: S3 / MinIO Settings
    S3_ENDPOINT: str = "http://minio:9000"
    # No defaults: the well-known MinIO "minioadmin" pair is the first thing
    # anyone tries. Set these in .env (they match MINIO_ROOT_USER/PASSWORD).
    S3_ACCESS_KEY: str = Field(min_length=3)
    S3_SECRET_KEY: str = Field(min_length=8)
    S3_BUCKET_NAME: str = "fraud-artifacts"
    S3_REGION: str = "us-east-1"
    URL_EXPIRATION_SECONDS: int = 900 # 15 minutes

    class Config:
        env_file = ".env"

settings = Settings()
