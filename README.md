# Coffee Shop API — User Management Module

Production-ready FastAPI application with complete user management functionality.

## Features

- **Registration** with email uniqueness validation
- **JWT Authentication** (access + refresh tokens)
- **Email Verification** (code printed to console)
- **Role-Based Access Control** (User / Admin)
- **Automatic Cleanup** of unverified users via Celery
- **Async Architecture** with SQLAlchemy + asyncpg
- **OpenAPI Documentation** (Swagger UI)

---

## Tech Stack

| Component | Technology |
|-----------|------------|
| Framework | FastAPI |
| Runtime | Python 3.12, Uvicorn |
| Database | PostgreSQL 16 |
| ORM | SQLAlchemy 2.0 (async) |
| Migrations | Alembic |
| Auth | JWT (PyJWT), bcrypt |
| Background Tasks | Celery + Redis |
| Containerization | Docker, docker-compose |

---

## Project Architecture

```
coffee_shop/
├── app/
│   ├── main.py                 # FastAPI entry point
│   ├── config.py               # Settings (env-based)
│   ├── database.py             # Async SQLAlchemy setup
│   ├── api/
│   │   ├── deps.py             # Auth dependencies (JWT, roles)
│   │   └── v1/
│   │       ├── router.py       # V1 router aggregation
│   │       ├── auth.py         # Auth endpoints
│   │       └── users.py        # User CRUD endpoints
│   ├── core/
│   │   ├── security.py         # JWT tokens, password hashing
│   │   └── exceptions.py       # Custom HTTP exceptions
│   ├── models/
│   │   └── user.py             # User SQLAlchemy model
│   ├── schemas/
│   │   ├── auth.py             # Auth request/response schemas
│   │   └── user.py             # User request/response schemas
│   ├── services/
│   │   ├── auth.py             # Auth business logic
│   │   └── user.py             # User CRUD operations
│   └── tasks/
│       ├── celery_app.py       # Celery configuration
│       └── cleanup.py          # Unverified user cleanup
├── tests/
│   ├── conftest.py       # Shared fixtures (DB session, HTTP client, test users)
│   ├── test_auth.py      # Auth endpoints (signup, login, refresh, verify)
│   ├── test_users.py     # User endpoints (CRUD, RBAC, self-update)
│   └── test_health.py    # Health check
├── alembic/                    # Database migrations
│   ├── env.py
│   └── versions/
│       └── 001_initial_user_table.py
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml
├── .env.example
└── README.md
```

---

## PostgreSQL Database Schema

### Table: `users`

| Column | Type | Constraints | Description |
|--------|------|------------|-------------|
| `id` | `UUID` | PK, default uuid4 | Unique identifier |
| `email` | `VARCHAR(320)` | UNIQUE, NOT NULL, INDEX | User email |
| `hashed_password` | `VARCHAR(1024)` | NOT NULL | Bcrypt hash |
| `first_name` | `VARCHAR(100)` | NULLABLE | First name |
| `last_name` | `VARCHAR(100)` | NULLABLE | Last name |
| `role` | `ENUM('user','admin')` | NOT NULL, default `'user'` | User role |
| `is_verified` | `BOOLEAN` | NOT NULL, default `false` | Email verified |
| `verification_code` | `VARCHAR(10)` | NULLABLE | 6-digit code |
| `verification_expires_at` | `TIMESTAMPTZ` | NULLABLE | Code expiry |
| `created_at` | `TIMESTAMPTZ` | NOT NULL, default `now()` | Created time |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL, default `now()` | Updated time |

### Enum: `user_role`

```sql
CREATE TYPE user_role AS ENUM ('user', 'admin');
```

### Raw SQL (equivalent of migration)

```sql
CREATE TYPE user_role AS ENUM ('user', 'admin');

CREATE TABLE users (
    id              UUID PRIMARY KEY,
    email           VARCHAR(320) NOT NULL UNIQUE,
    hashed_password VARCHAR(1024) NOT NULL,
    first_name      VARCHAR(100),
    last_name       VARCHAR(100),
    role            user_role NOT NULL DEFAULT 'user',
    is_verified     BOOLEAN NOT NULL DEFAULT false,
    verification_code VARCHAR(10),
    verification_expires_at TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX ix_users_email ON users (email);
```

---

## Quick Start

### 1. Clone and configure

```bash
cp .env.example .env
# Edit .env and set a strong JWT_SECRET_KEY
```

### 2. Start all services

```bash
docker-compose up -d --build
```

This starts:
- **PostgreSQL** on port 5432 (internal)
- **Redis** on port 6379
- **FastAPI app** on port 8000
- **Celery worker** (background tasks)
- **Celery beat** (task scheduler)

### 3. Database migration

Migrations run automatically when the app container starts (`alembic upgrade head`).

To run manually:

```bash
# Apply all migrations
docker-compose exec app alembic upgrade head

# Rollback the last migration
docker-compose exec app alembic downgrade -1

# Create a new migration
docker-compose exec app alembic revision --autogenerate -m "description"
```

### 4. Open Swagger UI

Navigate to: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## API Endpoints

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/signup` | Register new user |
| POST | `/api/v1/auth/login` | Login, get JWT tokens |
| POST | `/api/v1/auth/refresh` | Refresh access token |
| POST | `/api/v1/auth/verify` | Verify email with code |

### Users

| Method | Endpoint | Access | Description |
|--------|----------|--------|-------------|
| GET | `/api/v1/me` | Auth | Current user profile |
| GET | `/api/v1/users` | Admin | List all users |
| GET | `/api/v1/users/{id}` | Admin | Get user by ID |
| PATCH | `/api/v1/users/{id}` | Owner/Admin | Update user |
| DELETE | `/api/v1/users/{id}` | Admin | Delete user |

### System

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |

---

## JWT Authentication

The API uses HS256 JWT tokens with a secret key from `.env`:

- **Access Token**: short-lived (default 30 min), used for API requests
- **Refresh Token**: long-lived (default 7 days), used to get new access tokens

Token payload:
```json
{
  "sub": "user-uuid",
  "exp": 1234567890,
  "iat": 1234567800,
  "type": "access",
  "role": "user"
}
```

Usage in requests:
```
Authorization: Bearer <access_token>
```

---

## Automatic Cleanup

Unverified users are automatically deleted after **2 days** (configurable via `UNVERIFIED_USER_CLEANUP_DAYS` in `.env`).

- Implemented via **Celery Beat** scheduled task
- Runs daily at 03:00 UTC
- Logs number of deleted users

---

## Testing

The project includes a full **pytest** test suite with async support.

### Running tests

```bash
# Make sure PostgreSQL and Redis are running
docker-compose up -d db redis

# Run all tests
python -m pytest tests/ -v

# Run a specific test file
python -m pytest tests/test_auth.py -v

# Run with short traceback
python -m pytest tests/ -v --tb=short
```

### Test coverage

| Area | Tests | What's covered |
|------|-------|---------------|
| Auth | 14 | Signup (success, duplicate, validation), login, refresh, verify |
| Users | 15 | GET /me, list, get by ID, PATCH (self/admin/RBAC), DELETE |
| System | 1 | Health check |

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `JWT_SECRET_KEY` | — | **Required.** Secret key for JWT signing |
| `JWT_ALGORITHM` | HS256 | JWT algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 30 | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | 7 | Refresh token lifetime |
| `POSTGRES_USER` | coffee_admin | DB username |
| `POSTGRES_PASSWORD` | coffee_secret_password | DB password |
| `POSTGRES_DB` | coffee_shop | DB name |
| `DATABASE_URL` | (auto) | Full connection string |
| `REDIS_URL` | redis://redis:6379/0 | Redis URL |
| `UNVERIFIED_USER_CLEANUP_DAYS` | 2 | Days before cleanup |
