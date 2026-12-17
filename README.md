# Biblioteca Midossi

Biblioteca Midossi is a full-stack web app for managing a school library catalogue. It provides a public book browser, user registration/login, personal profiles, and a permission-based admin area for managing books, users, and roles.

The project is built for IIS U. Midossi and uses Italian domain terms such as `libri`, `autori`, `utenti`, `istituto`, and `collocazioni` throughout the backend and database.

## Features

- Browse books with pagination and search, plus a recent-books endpoint
- View book details and cover images
- Register, log in, refresh sessions, and log out
- Cookie-based JWT authentication with server-side refresh-session rotation
- User profile (including profile picture and institute)
- Permission-based admin dashboard, user management, and roles listing
- Create, update, and delete books with thumbnail upload (creating an existing ISBN increments inventory)
- Design-first OpenAPI contract: one YAML source generates both the TypeScript Axios client and the FastAPI server skeleton
- PostgreSQL migrations managed by an embedded refinery migrator (`migrator/`)
- Single Docker image: builds generated clients and the React app, then runs migrations and serves the FastAPI API + SPA

## Tech stack

### Frontend

- React 19 + TypeScript 7
- Vite 8
- TanStack Router (file-based routes) + TanStack Query (server state)
- Mantine UI 9 (forms, modals, notifications, datatable)
- Tailwind CSS 4
- Axios (shared clients from the generated API client)
- Biome for linting/formatting
- Bun

### Backend

- Python 3.12
- FastAPI + Uvicorn
- AuthX JWT cookies (`access_token`, `refresh_token`)
- psycopg 3 / psycopg-pool
- Pydantic
- bcrypt
- Pillow for image conversion
- uv
- Ruff + Pyrefly

### Contract, migrations & infrastructure

- OpenAPI 3.1 contract: `contracts/biblioteca.yaml`
- openapi-generator-cli (version pinned in `openapitools.json`) → `typescript-axios` + `python-fastapi`
- Generated sources are **gitignored** and rebuilt with `bun run typesync`:
  - `src/api/` — TypeScript Axios client
  - `contracts_gen/biblioteca_api/` — FastAPI routers + Pydantic models
- PostgreSQL 18
- Refinery migrations in Rust (`migrator/` embeds `dbinit/V*.sql` at compile time)
- Docker / Docker Compose

## Project structure

```text
.
├── App.py                     # FastAPI entrypoint: mounts /api, uploads and built SPA
├── api/
│   ├── impl/                  # Implementations of generated Base*Api classes
│   ├── models/                # Internal Pydantic row/request models (snake_case)
│   ├── services/              # Reusable database/file/domain operations
│   ├── auth/                  # AuthX configuration, JWT helpers, user creation
│   └── lib/                   # Config, database pool, logging
├── contracts/
│   └── biblioteca.yaml        # API contract (single source of truth)
├── contracts_gen/             # Generated FastAPI server skeleton (gitignored)
├── dbinit/
│   └── V*__*.sql              # Refinery migrations (V0 create schema … latest)
├── migrator/                  # Rust refinery migrator; embeds dbinit/V*.sql
├── scripts/                   # typesync helper + dependency updater
├── src/                       # React frontend
│   ├── routes/                # TanStack Router pages
│   ├── components/            # UI components
│   ├── hooks/                 # TanStack Query hooks, generated API clients, auth
│   ├── types/                 # View-model types
│   └── theme.ts               # Mantine theme
├── public/                    # Static frontend assets
├── uploads/                   # Uploaded thumbnails/profile pictures (mounted in Docker)
├── Dockerfile                 # Migrator + typesync + frontend build + Python runtime
├── docker-compose.yml         # Local Docker deployment
├── template.docker-compose.yml# Production-style Compose template (external caddy_net)
├── template.env               # Example environment file
└── docs/                      # Project documentation
```

## Quick start with Docker

1. Copy the environment template:

```bash
cp template.env .env
```

2. Edit `.env`, especially:

```env
POSTGRES_PASSWORD=change-me
JWT_SECRET_KEY=replace-with-a-random-secret
ADMIN_PASSWORD=change-me
```

Generate a JWT secret with:

```bash
openssl rand -hex 32
```

3. Start the stack:

```bash
docker compose up --build
```

The app container waits for PostgreSQL to become healthy, runs pending migrations with `biblioteca-migrator`, then starts Uvicorn. A fresh PostgreSQL volume starts empty and is migrated automatically.

4. Open the app:

```text
http://localhost:4000
```

5. API documentation (Swagger UI) is available at:

```text
http://localhost:4000/api/docs
```

The backend creates a first administrator automatically if no user has the `admin` role and `ADMIN_PASSWORD` is set:

- username: `support`
- email: `support@localhost.com`
- password: value of `ADMIN_PASSWORD`
- institute: `ITT`

## Local development

### Requirements

- Python 3.12+ and `uv`
- Bun
- Rust toolchain (for `bun run migrate`)
- Java runtime (openapi-generator-cli needs a JRE for `bun run typesync`)
- PostgreSQL 18, or the Docker Compose PostgreSQL service

### Initial setup

```bash
cp template.env .env
bun install
uv sync
bun run typesync   # generates src/api/ and contracts_gen/
```

Generated clients are not committed, so `bun run typesync` is required after cloning and after any contract change.

### Start PostgreSQL and apply migrations

```bash
docker compose up -d postgres
bun run migrate
```

`bun run migrate` reads `DATABASE_URL` from `.env`. For host-side development keep `POSTGRES_HOST=localhost` in `.env`; Docker Compose overrides the host to the compose service name when running the app container.

### Run the backend

```bash
uv run uvicorn App:biblioteca --host 0.0.0.0 --port 4000 --reload
```

### Run the frontend

```bash
bun run dev
```

The Vite dev server runs on `http://localhost:3000` and proxies `/api` to `http://localhost:4000`.

## Useful scripts

```bash
bun run dev               # start Vite frontend dev server
bun run build             # build the frontend into dist/
bun run typesync          # regenerate src/api/ + contracts_gen/ from the contract
bun run typesync:client   # generate only the TypeScript Axios client
bun run typesync:server   # generate only the FastAPI server skeleton + format it
bun run migrate           # apply refinery migrations using DATABASE_URL
bun run lint              # Biome + Ruff (handwritten and generated configs)
bun run fmt               # format frontend/backend/generated code
bun run typecheck         # tsc --noEmit + pyrefly check
bun run duplicates        # jscpd duplication checks (client + server)
bun run everything        # lint + typecheck + fmt + duplicates
```

## Contract & codegen workflow

1. Edit `contracts/biblioteca.yaml` (paths, schemas, `operationId`).
2. Run `bun run typesync` to regenerate `src/api/` and `contracts_gen/biblioteca_api/`.
3. Implement endpoints in `api/impl/` as subclasses of the generated `Base*Api` classes, using generated transport models.
4. Never edit generated files by hand.

## Main routes

Frontend pages:

- `/` — public book catalogue
- `/books/$id` — book details
- `/login` — login
- `/register` — registration
- `/users/me` — current user profile (requires auth)
- `/dashboard` — admin dashboard (requires `view_dashboard` permission)
- `/userlist` — user management (requires `view_users` or `edit_user` permission)

Backend route groups (all under `/api`):

- `/api/auth/*` — register, login, refresh, logout
- `/api/books/*` — catalogue and book management
- `/api/users/*` — profile and user management
- `/api/roles/` — roles with their permissions
- `/health` — health check (root, outside `/api`)

## Roles & permissions

Access is permission-based. Seeded roles (lower `position` = higher rank):

| Role | Position | Permissions |
| --- | --- | --- |
| `admin` | 1 | all |
| `bibliotecario` | 2 | `view_books`, `create_book`, `edit_book`, `delete_book`, `view_users`, `view_dashboard` |
| `utente` | 3 | `view_books` |

- Registration always assigns the `utente` role.
- Book create/update/delete require the matching `_book` permissions.
- User listing and roles require `view_users`; user update/delete additionally enforce the role hierarchy (you cannot modify/delete users of equal or higher rank, nor assign a role of equal or higher rank).
- The bootstrap administrator has the `admin` role and all permissions.

## Institutes

- Users (`Istituto`): `EXT`, `ITT`, `LAC`, `LAV` — external users are allowed.
- Books/collocations (`BookIstituto`): `ITT`, `LAC`, `LAV` — `EXT` is rejected by the contract, API models, and database enum.

## More documentation

- [`docs/getting-started.md`](docs/getting-started.md)
- [`docs/project-overview.md`](docs/project-overview.md)
- [`docs/api.md`](docs/api.md)
- [`docs/deployment.md`](docs/deployment.md)
