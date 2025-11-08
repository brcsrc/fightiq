# Development Guide

This guide covers how to set up and run the FightIQ application locally for development.

---

## Backend Setup (Django)

### 1. Navigate to Backend Directory

```bash
cd backend
```

### 2. Create Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate  # On macOS/Linux
# On Windows: venv\Scripts\activate
```

### 3. Install Python Dependencies

Install all required packages from the `requirements.txt` file:

```bash
pip install -r requirements.txt
```

This will install:
- Django 5.2.5 and Django REST Framework
- PostgreSQL adapter (psycopg2-binary)
- CORS headers middleware
- Environment variable loader (python-dotenv)
- HTTP client (requests) for Strava API
- OpenAI SDK for AI Coach
- Testing tools (pytest, pytest-django)

### 4. Set Up PostgreSQL Database

Choose one of the following options:

#### A. Using Homebrew (macOS)

1. **Install PostgreSQL** (if not already installed):
   ```bash
   brew install postgresql@15
   # Or for latest version:
   brew install postgresql
   ```

2. **Start PostgreSQL**:
   ```bash
   brew services start postgresql@15
   # Or if you installed the latest version:
   brew services start postgresql
   ```

3. **Create the database**:
   ```bash
   createdb fightiq
   # Or using psql:
   psql postgres
   CREATE DATABASE fightiq;
   \q
   ```

#### B. Using Docker

1. **Run PostgreSQL in a Docker container**:
   ```bash
   docker run --name fightiq-postgres \
     -e POSTGRES_USER=postgres \
     -e POSTGRES_PASSWORD=postgres \
     -e POSTGRES_DB=fightiq \
     -p 5432:5432 \
     -d postgres:15
   ```

2. **Verify the container is running**:
   ```bash
   docker ps
   ```

3. **The database is automatically created** with the name `fightiq` as specified in the `POSTGRES_DB` environment variable.

**Note:** When using Docker, update your `backend/config/.env` file with:
```env
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5432
DB_NAME=fightiq
```

**To stop the Docker container:**
```bash
docker stop fightiq-postgres
```

**To start it again:**
```bash
docker start fightiq-postgres
```

### 5. Create Environment File

Create `backend/config/.env` with the following variables:

```env
# Django
SECRET_KEY=your-secret-key-here-generate-a-random-string
DEBUG=True

# Database
DB_NAME=fightiq
DB_USER=your-postgres-username
DB_PASSWORD=your-postgres-password
DB_HOST=localhost
DB_PORT=5432

# Strava Integration (required for Strava features)
STRAVA_CLIENT_ID=your-strava-client-id
STRAVA_CLIENT_SECRET=your-strava-client-secret
STRAVA_VERIFY_TOKEN=dev-verify-token

# OpenAI (required for AI Coach feature)
OPENAI_API_KEY=your-openai-api-key

# Frontend URL (for CORS)
FRONTEND_URL=http://localhost:3000
```

**Note:** 
- Generate a secure `SECRET_KEY` using: `python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'`
- For Strava integration, create an app at https://www.strava.com/settings/api
- For OpenAI, get an API key from https://platform.openai.com/api-keys

### 6. Run Database Migrations

```bash
python manage.py migrate
```

This will create all necessary database tables.

### 7. Create Superuser (Optional)

For accessing the Django admin panel:

```bash
python manage.py createsuperuser
```

Follow the prompts to create an admin account.

### 8. Start the Development Server

```bash
python manage.py runserver
```

The backend API will be available at **http://localhost:8000**

- API endpoints: `http://localhost:8000/api/`
- Admin panel: `http://localhost:8000/admin/`

---

## Frontend Setup (Next.js)

### 1. Navigate to Frontend Directory

```bash
cd frontend
```

### 2. Install Dependencies

```bash
npm install
```

### 3. Create Environment File (Optional)

Create `frontend/.env.local` with:

```env
# Backend API URL (defaults to http://localhost:8000/api if not set)
NEXT_PUBLIC_API_BASE=http://localhost:8000/api

# Google Maps API Key (required for route visualization)
NEXT_PUBLIC_GOOGLE_MAPS_API_KEY=your-google-maps-api-key
```

**Note:**
- The API base URL defaults to `http://localhost:8000/api` if not specified
- For Google Maps, get an API key from https://console.cloud.google.com/
- Enable the "Maps JavaScript API" in your Google Cloud project

### 4. Start the Development Server

```bash
npm run dev
```

The frontend will be available at **http://localhost:3000**

---

## Running the Full Application

### Terminal 1: Backend

```bash
cd backend
source venv/bin/activate  # If not already activated
python manage.py runserver
```

### Terminal 2: Frontend

```bash
cd frontend
npm run dev
```

### Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000/api
- **Django Admin**: http://localhost:8000/admin

---

## Environment Variables Summary

### Backend (`backend/config/.env`)

| Variable | Required | Description |
|----------|----------|-------------|
| `SECRET_KEY` | ✅ | Django secret key |
| `DB_NAME` | ✅ | PostgreSQL database name |
| `DB_USER` | ✅ | PostgreSQL username |
| `DB_PASSWORD` | ✅ | PostgreSQL password |
| `DB_HOST` | ❌ | Database host (default: localhost) |
| `DB_PORT` | ❌ | Database port (default: 5432) |
| `STRAVA_CLIENT_ID` | ✅ | Strava OAuth client ID |
| `STRAVA_CLIENT_SECRET` | ✅ | Strava OAuth client secret |
| `STRAVA_VERIFY_TOKEN` | ❌ | Webhook verification token (default: dev-verify-token) |
| `OPENAI_API_KEY` | ✅ | OpenAI API key for AI Coach |
| `FRONTEND_URL` | ❌ | Frontend URL for CORS (default: http://localhost:3000) |

### Frontend (`frontend/.env.local`)

| Variable | Required | Description |
|----------|----------|-------------|
| `NEXT_PUBLIC_API_BASE` | ❌ | Backend API URL (default: http://localhost:8000/api) |
| `NEXT_PUBLIC_GOOGLE_MAPS_API_KEY` | ✅ | Google Maps API key for route visualization |

---

## API Structure

The backend API is organized under `/api/`:

- **Authentication**: `/api/signup/`, `/api/login/`, `/api/me/`
- **Strava**: `/api/strava/authorize/`, `/api/strava/callback/`, `/api/strava/webhook/`
- **Training**: `/api/workouts/`, `/api/recovery/`, etc. (via `apps.training.urls`)
- **Health**: Check-in endpoints (via `apps.health.urls`)
- **Coach**: `/api/coach/` (via `apps.coach.urls`)

### Authentication

The app uses **DRF Token Authentication**:
- Tokens are stored in browser `localStorage` as `fiq_token`
- Frontend automatically attaches `Authorization: Token <token>` headers
- Most endpoints require authentication (`IsAuthenticated` permission)

---

## Common Development Tasks

### Running Migrations

After pulling new changes that include migrations:

```bash
cd backend
python manage.py migrate
```

### Creating New Migrations

After modifying models:

```bash
cd backend
python manage.py makemigrations
python manage.py migrate
```

### Running Tests

```bash
cd backend
pytest
# Or with Django test runner:
python manage.py test
```

### Accessing Django Shell

```bash
cd backend
python manage.py shell
```

### Frontend Linting

```bash
cd frontend
npm run lint
```

### Building for Production

**Frontend:**
```bash
cd frontend
npm run build
npm start
```

**Backend:**
```bash
cd backend
# Set DEBUG=False in config/.env
python manage.py collectstatic  # If using static files
# Use a production WSGI server like gunicorn
```

---

## Troubleshooting

### Backend Issues

**Database connection errors:**
- Ensure PostgreSQL is running
- Verify database credentials in `config/.env`
- Check that the database exists: `psql -l | grep fightiq`

**Missing environment variables:**
- Ensure `backend/config/.env` exists and contains all required variables
- Check that `SECRET_KEY`, `STRAVA_CLIENT_ID`, `STRAVA_CLIENT_SECRET`, and `OPENAI_API_KEY` are set

**Import errors:**
- Ensure virtual environment is activated
- Verify all dependencies are installed: `pip list`

**CORS errors:**
- Verify `FRONTEND_URL` in `config/.env` matches your frontend URL
- Check that `CorsMiddleware` is first in `MIDDLEWARE` (it should be)

### Frontend Issues

**API connection errors:**
- Ensure backend is running on port 8000
- Check `NEXT_PUBLIC_API_BASE` in `.env.local` (or verify default)
- Verify CORS is configured correctly in backend

**Google Maps not loading:**
- Verify `NEXT_PUBLIC_GOOGLE_MAPS_API_KEY` is set in `.env.local`
- Check that the API key has "Maps JavaScript API" enabled
- Verify billing is enabled in Google Cloud Console

**Build errors:**
- Clear `.next` directory: `rm -rf .next`
- Reinstall dependencies: `rm -rf node_modules && npm install`

---

## Quick Start Checklist

- [ ] Install PostgreSQL and create database
- [ ] Set up Python virtual environment in `backend/`
- [ ] Install Python dependencies
- [ ] Create `backend/config/.env` with all required variables
- [ ] Run `python manage.py migrate`
- [ ] Install Node.js dependencies in `frontend/` (`npm install`)
- [ ] Create `frontend/.env.local` (optional, has defaults)
- [ ] Start backend: `python manage.py runserver`
- [ ] Start frontend: `npm run dev`
- [ ] Access app at http://localhost:3000

---

## Additional Resources

- [Django Documentation](https://docs.djangoproject.com/)
- [Django REST Framework Documentation](https://www.django-rest-framework.org/)
- [Next.js Documentation](https://nextjs.org/docs)
- [Strava API Documentation](https://developers.strava.com/)
- [Google Maps Platform](https://developers.google.com/maps)
