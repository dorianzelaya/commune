-- Approved snapshots are prepared separately from the Saints & Feasts draft.
-- Apply this schema only in the intended environment. An empty store is inactive.
CREATE SCHEMA saints_feasts_publication;
REVOKE ALL ON SCHEMA saints_feasts_publication FROM PUBLIC;

CREATE TABLE saints_feasts_publication.release (
    id text PRIMARY KEY CHECK (id ~ '^[0-9a-f]{64}$'),
    approval_ref text CHECK (btrim(approval_ref) <> ''),
    approved boolean GENERATED ALWAYS AS (approval_ref IS NOT NULL) STORED,
    directory jsonb NOT NULL CHECK (jsonb_typeof(directory) = 'object'),
    UNIQUE (id, approved)
);

CREATE TABLE saints_feasts_publication.calendar_day (
    release_id text REFERENCES saints_feasts_publication.release (id),
    profile text CHECK (profile IN ('us_ascension_sunday', 'us_ascension_thursday')),
    day date,
    lang text CHECK (lang IN ('en', 'es')),
    payload jsonb NOT NULL CHECK (jsonb_typeof(payload) = 'object'),
    PRIMARY KEY (release_id, profile, day, lang)
);

CREATE TABLE saints_feasts_publication.active_release (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    release_id text NOT NULL,
    approved boolean GENERATED ALWAYS AS (true) STORED,
    FOREIGN KEY (release_id, approved) REFERENCES saints_feasts_publication.release (id, approved)
);

CREATE TABLE saints_feasts_publication.workflow_schema (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    definition_sha256 text NOT NULL,
    catalog_sha256 text NOT NULL
);

CREATE TABLE saints_feasts_publication.review_receipt (
    release_id text PRIMARY KEY REFERENCES saints_feasts_publication.release (id),
    approval jsonb NOT NULL CHECK (jsonb_typeof(approval) = 'object'),
    selection jsonb NOT NULL CHECK (jsonb_typeof(selection) = 'object')
);

CREATE TABLE saints_feasts_publication.activation_event (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    approval_payload jsonb NOT NULL CHECK (jsonb_typeof(approval_payload) = 'object'),
    happened_at timestamptz NOT NULL DEFAULT now()
);

CREATE FUNCTION saints_feasts_publication.protect_release() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        IF NEW.approval_ref IS NULL THEN
            RETURN NEW;
        END IF;
    ELSIF TG_OP = 'UPDATE' THEN
        IF OLD.approval_ref IS NULL AND NEW.approval_ref IS NOT NULL
           AND NEW.id = OLD.id AND NEW.directory = OLD.directory THEN
            RETURN NEW;
        END IF;
    END IF;
    RAISE EXCEPTION 'Publication snapshots are append-only and seal once'
        USING ERRCODE = 'check_violation';
END;
$$;

CREATE TRIGGER protect_release BEFORE INSERT OR UPDATE OR DELETE
    ON saints_feasts_publication.release FOR EACH ROW
    EXECUTE FUNCTION saints_feasts_publication.protect_release();

CREATE FUNCTION saints_feasts_publication.protect_calendar() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    sealed boolean;
BEGIN
    IF TG_OP = 'INSERT' THEN
        -- Take the same row lock as the sealing UPDATE to prevent a
        -- concurrent append after an approved snapshot becomes readable.
        SELECT approved INTO STRICT sealed FROM saints_feasts_publication.release
         WHERE id = NEW.release_id FOR UPDATE;
        IF NOT sealed THEN
            RETURN NEW;
        END IF;
    END IF;
    RAISE EXCEPTION 'Calendar snapshots are append-only before approval'
        USING ERRCODE = 'check_violation';
END;
$$;

CREATE TRIGGER protect_calendar BEFORE INSERT OR UPDATE OR DELETE
    ON saints_feasts_publication.calendar_day FOR EACH ROW
    EXECUTE FUNCTION saints_feasts_publication.protect_calendar();

CREATE FUNCTION saints_feasts_publication.protect_workflow_record() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Publication review and activation records are append-only'
        USING ERRCODE = 'check_violation';
END;
$$;

CREATE TRIGGER protect_review_receipt BEFORE UPDATE OR DELETE
    ON saints_feasts_publication.review_receipt FOR EACH ROW
    EXECUTE FUNCTION saints_feasts_publication.protect_workflow_record();

CREATE TRIGGER protect_activation_event BEFORE UPDATE OR DELETE
    ON saints_feasts_publication.activation_event FOR EACH ROW
    EXECUTE FUNCTION saints_feasts_publication.protect_workflow_record();
