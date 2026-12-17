# API reference

All backend API endpoints are served under `/api`.

Example local base URL:

```text
http://localhost:4000/api
```

Interactive OpenAPI docs:

```text
http://localhost:4000/api/docs
```

Authentication uses HTTP-only cookies set by login/refresh. Endpoints marked "authenticated" require a valid `access_token` cookie.

## Auth

### Register

```http
POST /api/auth/register
```

Returns `201`. JSON body:

```json
{
  "nome": "Mario",
  "cognome": "Rossi",
  "username": "mrossi",
  "email": "mario@example.com",
  "password": "password",
  "istituto": "ITT"
}
```

`istituto` accepts `EXT`, `ITT`, `LAC`, `LAV`. New users get the `utente` role.

### Login

```http
POST /api/auth/login
```

JSON body:

```json
{
  "login": "mrossi",
  "password": "password"
}
```

`login` accepts either username or email. On success, sets HTTP-only JWT cookies and stores a refresh session.

### Refresh session

```http
POST /api/auth/refresh
```

Requires a valid refresh cookie. Rotates/revokes the refresh session and sets new cookies.

### Logout

```http
POST /api/auth/logout
```

Revokes the refresh session and clears authentication cookies.

## Books

### List books

```http
GET /api/books/?page=1&limit=12&search=term
```

Query parameters:

- `page` — page number, default `1`
- `limit` — books per page, default `12`
- `search` — optional title/author/genre search

The route in the contract is `/books/` (trailing slash).

### Recent books

```http
GET /api/books/recent?limit=5
```

`limit` is `1..50`.

### Book detail

```http
GET /api/books/{book_id}
```

### Create book

```http
POST /api/books/
```

Requires `create_book`. Returns `201` (also for an existing ISBN, which increments inventory).

`multipart/form-data`:

- `data` — JSON string matching the create book payload
- `thumbnail` — optional uploaded image

Example `data` value:

```json
{
  "isbn": "9780000000000",
  "titolo": "Example Book",
  "genere": ["Narrativa"],
  "quantita": 3,
  "casaEditrice": "Example Publisher",
  "descrizione": "Short description",
  "istituto": "ITT",
  "scaffale": "A01",
  "nomeAutore": ["Italo"],
  "cognomeAutore": ["Calvino"]
}
```

`istituto` must be `ITT`, `LAC`, or `LAV` (`EXT` is invalid for books).

### Update book

```http
PUT /api/books/{book_id}
```

Requires `edit_book`.

`multipart/form-data`:

- `updatedBook` — JSON string with fields to update
- `file` — optional replacement image

### Delete book

```http
DELETE /api/books/{book_id}
```

Requires `delete_book`.

## Users

### Current profile

```http
GET /api/users/me
```

Requires authentication.

### Update current profile

```http
PUT /api/users/me
```

Requires authentication. `multipart/form-data` with a `profile_update` part (JSON matching `UserProfileUpdate`: `nome`, `cognome`, `email`, `bio`, `istituto`) and an optional `file` image.

### List users

```http
GET /api/users/get-users?offset=0&limit=10
```

Requires `view_users`. `limit` is `1..100`.

### Recent users

```http
GET /api/users/recent?limit=5
```

Requires `view_users`. `limit` is `1..100`.

### Update user

```http
PUT /api/users/update-user/{user_id}
```

Requires authentication and role hierarchy: the target must be lower rank than the caller, and a new role must also be lower rank. JSON body:

```json
{
  "user_data": {
    "nome": "Mario",
    "cognome": "Rossi",
    "username": "mrossi",
    "email": "mario@example.com",
    "ruolo": 2
  }
}
```

`ruolo` is the target `roles.id`.

### Delete user

```http
DELETE /api/users/{user_id}
```

Requires authentication and role hierarchy. Returns `409` if the user still has reservations (`prenotazioni`).

## Roles

```http
GET /api/roles/
```

Returns all roles with their permissions. Requires `view_users`.

## Health

```http
GET /health
```

Root endpoint (not under `/api`). Returns:

```json
{ "status": "ok" }
```

## Validation and errors

- Book payload validation errors return `400`.
- Missing/invalid auth returns `401`; permission failures return `403`.
- Not-found resources return `404`; delete conflicts return `409`.
