# Deployment notes

## Docker image

The `Dockerfile` has multiple stages:

1. `migrator` — compiles the Rust refinery migrator (`migrator/`), embedding `dbinit/V*.sql`.
2. `typesync` — runs openapi-generator (with JRE) to generate `src/api/` and `contracts_gen/` from `contracts/biblioteca.yaml`; generated sources are gitignored so they are built here.
3. `build` — Bun installs frontend dependencies and builds the React app into `dist/`.
4. Runtime — Python/uv installs backend dependencies, copies the API, generated server package, frontend build and migrator binary.

The final container serves both:

- the API under `/api`
- the built frontend from `dist/`
- uploaded files from `/uploads`

On startup it runs `biblioteca-migrator && exec .venv/bin/uvicorn App:biblioteca --host 0.0.0.0 --port 4000`. The migrator is a no-op when the schema is up to date, then exec hands PID 1 to Uvicorn so SIGTERM reaches the server.

## Local Compose deployment

Use:

```bash
docker compose up --build -d
```

Services:

- `biblioteca` — app container on port `4000`; waits for `postgres` healthcheck, then runs migrations and starts Uvicorn
- `postgres` — PostgreSQL 18 database with `pg_isready` healthcheck

Persistent data:

- `biblioteca-pgdata` Docker volume for PostgreSQL
- `./uploads` bind mount for uploaded files

The Compose file overrides `POSTGRES_HOST: postgres` and `DATABASE_URL` for the app container so a `.env` intended for host-side development (`POSTGRES_HOST=localhost`) still targets the compose database.

## Environment variables

Important variables from `template.env`:

```env
POSTGRES_DB=postgres
POSTGRES_USER=biblioteca
POSTGRES_PASSWORD=password
POSTGRES_PORT=5432
POSTGRES_HOST=localhost
POSTGRES_SCHEMA=public
DATABASE_URL="postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@${POSTGRES_HOST}:${POSTGRES_PORT}/${POSTGRES_DB}"
JWT_SECRET_KEY=verysecurekey
JWT_COOKIE_SECURE=false
ADMIN_PASSWORD=admin
```

`DATABASE_URL` is used by the migrator (`bun run migrate` locally and the container startup) and its password is interpolated from `POSTGRES_*`; URL-encode the password if it contains reserved URL characters. The Python app itself builds its connection from `POSTGRES_*`.

For production:

- use a strong `POSTGRES_PASSWORD`
- use a strong `JWT_SECRET_KEY`
- set `JWT_COOKIE_SECURE=true` when serving over HTTPS
- consider enabling `JWT_COOKIE_CSRF_PROTECT=true`
- do not expose PostgreSQL publicly unless required

## Reverse proxy deployment

`template.docker-compose.yml` shows a production-style setup where the app joins an external `caddy_net` network and does not publish ports directly.

Typical pattern:

1. Create or use an external reverse-proxy network.
2. Attach `biblioteca` to that network.
3. Let Caddy, Traefik, or Nginx route HTTPS traffic to `biblioteca:4000`.

The template tags the image as `milkyicedtea/biblioteca:latest`.

## Database migrations

Schema changes live in `dbinit/V*__*.sql` and are applied by the embedded refinery migrator (`migrator/`):

- Local development: `bun run migrate` (reads `DATABASE_URL` from `.env`).
- Docker: the app image runs `biblioteca-migrator` on startup before Uvicorn, after `postgres` is healthy.

New Docker volumes start with an empty database; do not mount `dbinit/` into `docker-entrypoint-initdb.d`.

To add a migration, create `dbinit/V{n}__{name}.sql` (version greater than the last), run `bun run migrate`, and rebuild the image so the embedded set updates.
