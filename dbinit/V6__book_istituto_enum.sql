-- V6: Restrict collocazioni.istituto to book institutes (ITT, LAC, LAV).
-- Users keep istituto_enum because they can be external (EXT).

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'book_istituto_enum') THEN
        CREATE TYPE book_istituto_enum AS ENUM ('ITT', 'LAC', 'LAV');
    END IF;

    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'collocazioni'
          AND column_name = 'istituto'
          AND udt_name = 'istituto_enum'
    ) THEN
        ALTER TABLE collocazioni
            ALTER COLUMN istituto TYPE book_istituto_enum
            USING istituto::text::book_istituto_enum;
    END IF;
END $$;
