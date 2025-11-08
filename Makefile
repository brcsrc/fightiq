.PHONY: help run-dev setup-backend setup-frontend start-backend start-frontend stop-postgres clean

# Default target
help:
	@echo "FightIQ Development Makefile"
	@echo ""
	@echo "Available targets:"
	@echo "  make run-dev          - Set up and run both backend and frontend"
	@echo "  make setup-backend    - Set up backend (venv, deps, postgres, env)"
	@echo "  make setup-frontend   - Set up frontend (npm install)"
	@echo "  make start-backend    - Start Django development server"
	@echo "  make start-frontend   - Start Next.js development server"
	@echo "  make stop-postgres    - Stop PostgreSQL Docker container"
	@echo "  make clean            - Clean Python cache files"

# Main development target - runs both backend and frontend
run-dev: setup-backend setup-frontend
	@echo "Starting development servers..."
	@echo "Backend will run on http://localhost:8000"
	@echo "Frontend will run on http://localhost:3000"
	@echo ""
	@echo "Press Ctrl+C to stop both servers"
	@trap 'kill 0' EXIT; \
	$(MAKE) start-backend & \
	$(MAKE) start-frontend & \
	wait

# Backend setup
setup-backend:
	@echo "Setting up backend..."
	@cd backend && \
	if [ ! -d "venv" ]; then \
		echo "Creating Python virtual environment..."; \
		python3 -m venv venv; \
	fi
	@cd backend && \
	echo "Installing Python dependencies..."; \
	. venv/bin/activate && pip install -q -r requirements.txt
	@echo "Checking PostgreSQL Docker container..."
	@if ! docker ps -a --format '{{.Names}}' | grep -q '^fightiq-postgres$$'; then \
		echo "Creating PostgreSQL Docker container..."; \
		docker run --name fightiq-postgres \
			-e POSTGRES_USER=postgres \
			-e POSTGRES_PASSWORD=postgres \
			-e POSTGRES_DB=fightiq \
			-p 5432:5432 \
			-d postgres:15 > /dev/null; \
		echo "Waiting for PostgreSQL to be ready..."; \
		sleep 3; \
	elif ! docker ps --format '{{.Names}}' | grep -q '^fightiq-postgres$$'; then \
		echo "Starting existing PostgreSQL container..."; \
		docker start fightiq-postgres > /dev/null; \
		echo "Waiting for PostgreSQL to be ready..."; \
		sleep 2; \
	else \
		echo "PostgreSQL container is already running."; \
	fi
	@cd backend && \
	if [ ! -f "config/.env" ]; then \
		echo "Creating config/.env file..."; \
		touch config/.env; \
		echo "SECRET_KEY=$$(python3 -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())')" >> config/.env; \
		echo "DEBUG=True" >> config/.env; \
		echo "DB_NAME=fightiq" >> config/.env; \
		echo "DB_USER=postgres" >> config/.env; \
		echo "DB_PASSWORD=postgres" >> config/.env; \
		echo "DB_HOST=localhost" >> config/.env; \
		echo "DB_PORT=5432" >> config/.env; \
		echo "STRAVA_CLIENT_ID=your-strava-client-id" >> config/.env; \
		echo "STRAVA_CLIENT_SECRET=your-strava-client-secret" >> config/.env; \
		echo "STRAVA_VERIFY_TOKEN=dev-verify-token" >> config/.env; \
		echo "OPENAI_API_KEY=your-openai-api-key" >> config/.env; \
		echo "FRONTEND_URL=http://localhost:3000" >> config/.env; \
		echo "Created config/.env with default values. Please update with your actual API keys."; \
	else \
		echo "config/.env already exists. Skipping creation."; \
	fi
	@cd backend && \
	echo "Running database migrations..."; \
	. venv/bin/activate && python manage.py migrate --noinput
	@echo "Backend setup complete!"

# Frontend setup
setup-frontend:
	@echo "Setting up frontend..."
	@cd frontend && \
	if [ ! -d "node_modules" ]; then \
		echo "Installing npm dependencies..."; \
		npm install; \
	else \
		echo "node_modules already exists. Skipping npm install."; \
	fi
	@echo "Frontend setup complete!"

# Start backend server
start-backend:
	@cd backend && \
	. venv/bin/activate && \
	echo "Starting Django development server on http://localhost:8000..." && \
	python manage.py runserver

# Start frontend server
start-frontend:
	@cd frontend && \
	export NEXT_PUBLIC_API_BASE=http://localhost:8000/api && \
	echo "Starting Next.js development server on http://localhost:3000..." && \
	npm run dev

# Stop PostgreSQL container
stop-postgres:
	@if docker ps --format '{{.Names}}' | grep -q '^fightiq-postgres$$'; then \
		echo "Stopping PostgreSQL container..."; \
		docker stop fightiq-postgres; \
	else \
		echo "PostgreSQL container is not running."; \
	fi

# Clean Python cache files
clean:
	@echo "Cleaning Python cache files..."
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -name "*.pyc" -delete 2>/dev/null || true
	@find . -name "*.pyo" -delete 2>/dev/null || true
	@echo "Clean complete!"
