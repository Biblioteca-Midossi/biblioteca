# Getting started

This guide explains the simplest way to run Biblioteca Midossi.

## 1. Create the environment file

```bash
cp template.env .env
```

Change at least these values:

```env
POSTGRES_PASSWORD=change-me
JWT_SECRET_KEY=replace-with-a-random-secret
ADMIN_PASSWORD=change-me
```

Generate a strong JWT secret with:

```bash
openssl rand -hex 32
```

`DATABASE_URL` in the template is derived from the `POSTGRES_*` values. URL-encode the password if it contains reserved URL characters.

## 2. Run with Docker

```bash
docker compose up --build
```

The app container waits for PostgreSQL to be healthy, runs pending refinery migrations, then starts Uvicorn. Open:

- App: `http://localhost:4000`
- API docs: `http://localhost:4000/api/docs`
- Health check: `http://localhost:4000/health`

## 3. First administrator

When the backend starts, it checks whether any user has the `admin` role. If not, and `ADMIN_PASSWORD` is set, it creates one:

```text
username: support
email: support@localhost.com
password: value of ADMIN_PASSWORD
role: admin
istituto: ITT
```

## 4. Run in development mode

Requirements: Python 3.12+ with `uv`, Bun, Rust (for the migrator), a Java runtime (for OpenAPI generation), and PostgreSQL (or Docker Compose).

Install dependencies and generate the gitignored clients:

```bash
bun install
uv sync
bun run typesync
```

Start PostgreSQL:

```bash
docker compose up -d postgres
```

If the backend runs on your host instead of inside Docker, keep this in `.env`:

```env
POSTGRES_HOST=localhost
```

Apply migrations:

```bash
bun run migrate
```

Start the API:

```bash
uv run uvicorn App:biblioteca --host 0.0.0.0 --port 4000 --reload
```

Start the frontend:

```bash
bun run dev
```

Use the frontend at `http://localhost:3000`.

Whenever `contracts/biblioteca.yaml` changes, re-run `bun run typesync`.
