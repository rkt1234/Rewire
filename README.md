# Rewire API

Backend for the Rewire riddle app: FastAPI, with Appwrite TablesDB for data and JWT auth.

## Architecture

```
request → middleware → routes.py (api_router) → controller routers → repositories → Appwrite TablesDB
```

| Layer | Folder | Responsibility |
|---|---|---|
| Entry point | `main.py` | Creates the app (middleware, error handlers), registers `api_router`, runs uvicorn. |
| Routes | `routes.py` | `api_router` (`/api/v1`): every controller's router is included here. |
| Controllers | `app/controllers/` | Each file has its router and route functions. Routes get `db` with `Depends(get_db)` and pass it to repositories. |
| Repositories | `app/repositories/` | Classes of `@staticmethod`s (`UserRepo`, `PolicyRepo`). Each method takes `db` as its first argument. |
| Models | `app/models/` | Dataclasses built from Appwrite rows (`from_row`). |
| Utils | `app/utils/database.py` | Appwrite connection setup: `db: TablesDB = Depends(get_db)`. |
| Schema | `app/utils/schema.py` | **Source of truth** for tables, columns and indexes. |
| Schemas | `app/schemas/` | Pydantic request/response models. |
| Auth deps | `app/utils/auth_deps.py` | `get_token_payload`: `auth_data: dict = Depends(get_token_payload)` gives the decoded JWT. |
| Middleware | `app/middleware/` | Request ID, request logging, auth (validates the JWT on every request). CORS is set in `main.py`. |
| Core | `app/core/` | Config, security (JWT, Argon2), errors, logging, startup checks. |

The Appwrite SDK is synchronous, so repository methods wrap each call in `run_in_threadpool` to keep the event loop free.

### Adding a feature (e.g. riddles)
1. Add a `Table(id="riddles", ...)` to `app/utils/schema.py` (and to `TABLES`), then run `python scripts/setup_appwrite.py`. The ID lives in code, not in `.env`. In the repo, use `table_id=RIDDLES.id`.
2. `app/models/riddle.py`: a model built from Appwrite rows
3. `app/repositories/riddle_repository.py`: `class RiddleRepo` with `@staticmethod async def get_riddle_by_id(db, riddle_id)` and so on
4. `app/schemas/riddle_schema.py`
5. `app/controllers/riddle_controller.py`:
   ```python
   riddle_router = APIRouter(prefix="/riddles", tags=["riddles"])


   @riddle_router.post("/", response_model=RiddleResponse)
   async def create_riddle(
       data: CreateRiddleRequest,
       db: TablesDB = Depends(get_db),
       auth_data: dict = Depends(get_token_payload),
   ):
       return await RiddleRepo.create_riddle(db, data.model_dump())
   ```
6. `routes.py`: `api_router.include_router(riddle_router)`

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env     # fill in the APPWRITE_* values and JWT_SECRET_KEY

python scripts/setup_appwrite.py   # creates the tables (safe to rerun)
python main.py                     # HOST/PORT/RELOAD come from .env
```

API docs: http://127.0.0.1:8000/docs (turned off in production).

**Startup check:** on boot, the server checks the Appwrite connection, API key, database ID and every table. If anything is missing, or doesn't respond within `STARTUP_CHECK_TIMEOUT_SECONDS`, it logs a `CRITICAL` error and exits instead of starting half-broken.

**API key scopes needed:** databases, tables, columns, indexes and rows (read and write), plus project policies for `/policies`.

## Endpoints (`/api/v1`)

| Method | Path | Auth | Controller | |
|---|---|---|---|---|
| POST | `/auth/signin` | – | signup | `{email, password, display_name?}`. Existing email: checks the password and signs in (200). New email: creates the account (201). Both return `{message, is_new_user, access_token, token_type, expires_in, user}` |
| POST | `/auth/signout` | Bearer | signup | Client deletes the token (JWTs are stateless) |
| GET | `/profile` | Bearer | profile | Your profile |
| PATCH | `/profile` | Bearer | profile | `{email?, display_name?}`, send only what changes |
| DELETE | `/profile` | Bearer | profile | Deletes your account |

Both controllers use `UserRepo` (`app/repositories/user_repo.py`), which has the CRUD methods for the `users` table.

**Auth:**
- `AuthMiddleware` checks the `Bearer` JWT on every request.
- Protected routes take `auth_data: dict = Depends(get_token_payload)`.
- Passwords are hashed with Argon2id (`app/core/security.py`).

**Error shape** (every error):
```json
{"error": {"code": "unauthorized", "message": "...", "details": null, "request_id": "..."}}
```
Appwrite failures return `502` with `code: "upstream_error"`. Every response includes `X-Request-ID` and `X-Process-Time-Ms` headers.

## Docker

```bash
docker build -t rewire-api .
docker run --env-file .env -p 8000:8000 rewire-api
```

## Development

```bash
pytest     # uses an in-memory fake TablesDB; never calls the real Appwrite
ruff check . && ruff format .
```
