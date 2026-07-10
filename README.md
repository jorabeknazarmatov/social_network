# Mini Social Network — Backend

Backend for a mini social network: users, posts, comments, likes, JWT auth,
simplified email verification, and background cleanup of stale unverified users.

Test assignment implementation — **Must-have** scope, built reliably and cleanly.

## Stack

- **Python 3.12**, **FastAPI** (REST / JSON)
- **PostgreSQL** + **SQLAlchemy 2.0** + **Alembic** migrations
- **Celery** + **Redis** (broker & background/periodic tasks)
- **JWT** auth (PyJWT), **bcrypt** password hashing
- **Docker** + **docker-compose**
- **pytest**, **ruff**, **black**

## Quick start (Docker)

```bash
cp .env.example .env      # adjust SECRET_KEY / ADMIN_API_KEY for anything real
docker compose up --build
```

This starts five services: `db` (Postgres), `redis`, `app` (API, runs migrations
on boot), `worker` (Celery worker), `beat` (Celery beat scheduler).

- API:     http://localhost:8000
- Swagger: http://localhost:8000/docs
- OpenAPI: http://localhost:8000/openapi.json
- Health:  http://localhost:8000/health

## Running tests locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

Tests run against in-memory SQLite (a portable `GUID` column type maps to native
`UUID` on Postgres and `CHAR(32)` on SQLite), so no database or broker is required.

## Project structure

```
app/
  core/         config, security (hash/JWT), auth dependencies
  db/           engine/session, declarative Base, portable GUID type
  models/       User, EmailVerificationToken, Post, Comment, Like
  schemas/      Pydantic request/response models + validation
  services/     business logic (verification tokens, cleanup)
  api/routes/   auth, users, posts, comments, likes, feed, admin
  worker/       Celery app + tasks (cleanup) + beat schedule
alembic/        migrations (0001 initial schema)
scripts/        entrypoint.sh (runs migrations then the process)
tests/          auth tests (register/login/protected endpoints)
```

## API overview

### Auth & users
| Method | Path | Notes |
|---|---|---|
| POST | `/auth/register` | creates user with `is_verified=false`, issues verification token |
| POST | `/auth/login` | `email` + `password` → JWT access token |
| GET  | `/auth/me` | current user (Bearer token) |
| POST | `/auth/request-verification` | issues a new verification token |
| GET  | `/auth/verify-email?token=...` | verifies email, sets `is_verified=true` |
| PATCH| `/users/me` | edit `full_name` / `username` |

### Posts / comments / likes
| Method | Path | Notes |
|---|---|---|
| GET | `/posts` | list; `page`, `page_size`, `q`, `date_from`, `date_to` |
| POST | `/posts` | create (verified only) |
| GET | `/posts/{id}` | detail with comments |
| PATCH | `/posts/{id}` | author only |
| DELETE | `/posts/{id}` | author only |
| GET | `/posts/{id}/comments` | list comments |
| POST | `/posts/{id}/comments` | add comment (verified only) |
| DELETE | `/posts/{post_id}/comments/{comment_id}` | comment author only |
| POST | `/posts/{id}/like` | like (not own post, once) |
| DELETE | `/posts/{id}/like` | remove like |

### Feed
| Method | Path | Notes |
|---|---|---|
| GET | `/all` | users → posts → like author ids; paginated |

### Admin (technical handle, header `X-Admin-Key`)
| Method | Path | Notes |
|---|---|---|
| POST | `/admin/cleanup-unverified` | run cleanup synchronously |
| POST | `/admin/cleanup-unverified/async` | enqueue Celery cleanup task |

## Permissions

- **Unverified** users: log in, view posts, like posts. Cannot create posts/comments.
- **Verified** users: create/edit/delete **their own** posts and comments.
- Violations return `401` / `403` / `404` as appropriate.

## Email verification & cleanup

- On registration a verification token is created with a TTL
  (`EMAIL_VERIFICATION_EXPIRE_HOURS`, default 24h). No real SMTP — the token is
  returned by `/auth/request-verification` and consumed by `/auth/verify-email`.
- Unverified users older than `UNVERIFIED_USER_TTL_HOURS` (default 48h) are removed
  by the Celery task `cleanup_unverified_users`, scheduled hourly via Celery beat,
  and also triggerable through the admin handles above.

## Example requests

```bash
# Register
curl -X POST localhost:8000/auth/register -H 'Content-Type: application/json' \
  -d '{"email":"m@example.com","username":"michael","full_name":"Michael","password":"password123"}'

# Login
curl -X POST localhost:8000/auth/login -H 'Content-Type: application/json' \
  -d '{"email":"m@example.com","password":"password123"}'

# Create post (verified user)
curl -X POST localhost:8000/posts -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' -d '{"title":"hello","content":"i love rust"}'

# Feed
curl localhost:8000/all
```

## Configuration

All settings come from environment variables (see `.env.example`): `SECRET_KEY`,
`ACCESS_TOKEN_EXPIRE_MINUTES`, `DATABASE_URL`, `EMAIL_VERIFICATION_EXPIRE_HOURS`,
`UNVERIFIED_USER_TTL_HOURS`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`,
`ADMIN_API_KEY`.
