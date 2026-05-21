from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite+aiosqlite:///./test.db"
    JWT_SECRET_KEY: str = "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "securepassword"
    FRONTEND_URL: str = "http://localhost:8501"
    MAX_FILE_SIZE_MB: int = 10
    
    # Phase 4: S3 / MinIO Settings
    S3_ENDPOINT: str = "http://minio:9000"
    S3_ACCESS_KEY: str = "minioadmin"
    S3_SECRET_KEY: str = "minioadmin"
    S3_BUCKET_NAME: str = "fraud-artifacts"
    S3_REGION: str = "us-east-1"
    URL_EXPIRATION_SECONDS: int = 900 # 15 minutes

    class Config:
        env_file = ".env"

settings = Settings()
