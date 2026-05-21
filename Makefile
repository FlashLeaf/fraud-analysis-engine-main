.PHONY: test up down migrate build

# Run pytest for security and analysis testing
test:
	pytest tests/ -v

# Build and start the docker compose stack in detached mode
up:
	docker compose up --build -d

# Stop and remove the docker compose stack
down:
	docker compose down

# Run Alembic migrations to upgrade the database schema
migrate:
	docker compose exec backend alembic upgrade head
