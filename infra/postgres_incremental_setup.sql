
BEGIN;

-- Add physical row identifiers and modification timestamps.

ALTER TABLE public.transactions

    ADD COLUMN IF NOT EXISTS source_row_id
        BIGINT GENERATED ALWAYS AS IDENTITY,

    ADD COLUMN IF NOT EXISTS updated_at
        TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP;


CREATE UNIQUE INDEX IF NOT EXISTS
    idx_transactions_source_row_id

ON public.transactions (source_row_id);


CREATE INDEX IF NOT EXISTS
    idx_transactions_updated_at

ON public.transactions (updated_at);


-- Automatically update the modification timestamp.

CREATE OR REPLACE FUNCTION public.set_updated_at()

RETURNS TRIGGER AS $$

BEGIN

    NEW.updated_at = clock_timestamp();

    RETURN NEW;

END;

$$ LANGUAGE plpgsql;


DROP TRIGGER IF EXISTS
    trg_transactions_updated_at

ON public.transactions;


CREATE TRIGGER trg_transactions_updated_at

BEFORE INSERT OR UPDATE

ON public.transactions

FOR EACH ROW

EXECUTE FUNCTION public.set_updated_at();


COMMIT;
