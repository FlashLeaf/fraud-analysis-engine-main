# Operational Runbook

## 1. Rotating JWT Secret Keys
To rotate the `JWT_SECRET_KEY`:
1. Generate a new secure 32-byte string (e.g., `openssl rand -hex 32`).
2. Update the `.env` file with the new `JWT_SECRET_KEY` on all backend instances.
3. Restart the backend container: `docker compose restart backend`.
**Impact:** All existing sessions will immediately be invalidated (users will get a 401 Unauthorized and be forced to log in again).

## 2. Rotating Database Credentials
To rotate DB credentials without downtime (if using advanced orchestrators) or with minimal downtime:
1. Access PostgreSQL directly and alter the user's password:
   `ALTER USER fraud_user WITH PASSWORD 'new_secure_password';`
2. Update `POSTGRES_PASSWORD` and the password inside `DATABASE_URL` in `.env` to match the new credentials.
3. Restart the backend containers immediately: `docker compose restart backend`.

## 3. Adjusting Rate Limits and Upload Size
- **Rate Limits:** Defined natively in code via `@limiter.limit("5/minute")`. In the future, this can be moved to `.env`.
- **Max File Size:** Controlled via `MAX_FILE_SIZE_MB` in `.env`. 
  - To change it: Edit `.env`, update the value, and restart the backend.
  - **Tests to run:** Execute `pytest tests/test_security.py::test_analysis_rejects_large_files` to verify the new boundary is enforced.

## 4. Running Database Migrations (Alembic)
We use Alembic for safe migrations, replacing the automatic `Base.metadata.create_all` which is dangerous for production data.

- **Local Development:**
  `make migrate` (runs `alembic upgrade head` inside the container).
- **Staging:**
  Apply migrations against a clone of the production database to verify they succeed without locking out tables.
- **Production:**
  Run `alembic upgrade head` during a planned maintenance window before deploying the new application code container.

## 5. Object Store (S3 / MinIO) Management

### Rotating Credentials
1. Using the MinIO Console (or AWS IAM), create a new access key and secret pair.
2. Update the `.env` file on all backend instances with the new `S3_ACCESS_KEY` and `S3_SECRET_KEY`.
3. Restart the backend container: `docker compose restart backend`.
4. Delete the old keys from the provider once you confirm the application is successfully generating URLs.

### Changing Bucket Name or Region
1. If modifying the bucket name or region, ensure the bucket exists in your object storage provider and has correct permissions.
2. Update `S3_BUCKET_NAME` or `S3_REGION` in the `.env` file.
3. Restart the backend. Note: Old artifacts stored in the previous bucket will not be migrated automatically, and attempts to refresh URLs for those jobs may fail.

### ILM (Information Lifecycle Management) Behavior
- By default, the `minio-setup` script configures a 7-day expiration policy for objects in the `fraud-artifacts` bucket.
- Once 7 days pass, MinIO/S3 will automatically purge the file contents to conserve storage.
- The `AnalysisJob` metadata will remain in PostgreSQL for audit purposes.
- If a user attempts to refresh an expired URL for an object that ILM has purged, the generated URL will return an XML error (`NoSuchKey`) when accessed by the browser. 
- The Streamlit frontend gracefully handles expirations by regenerating URLs; however, if the object is gone, the download will fail. If users report "File Not Found" errors on old analyses, instruct them to rerun the analysis.
