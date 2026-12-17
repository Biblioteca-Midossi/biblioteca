-- V3: Ensure utenti.id is named 'id'.
-- Original statement was `RENAME COLUMN id TO id`, which errors on PostgreSQL.
-- utenti.id has been `id` since the final schema, so this is a no-op kept to
-- preserve migration numbering.

SELECT 1;
