CREATE SCHEMA saints_feasts;
REVOKE ALL ON SCHEMA saints_feasts FROM PUBLIC;

CREATE TABLE saints_feasts.schema_version (
    version integer PRIMARY KEY CHECK (version = 1),
    schema_digest text NOT NULL,
    catalog_digest text NOT NULL
);

CREATE TABLE saints_feasts.release (
    id text PRIMARY KEY CHECK (id ~ '^[0-9a-f]{64}$'),
    state text NOT NULL DEFAULT 'draft' CHECK (state = 'draft'),
    imported_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE saints_feasts.source (
    release_id text REFERENCES saints_feasts.release (id),
    namespace text,
    source_key text,
    payload jsonb NOT NULL,
    PRIMARY KEY (release_id, namespace, source_key)
);

CREATE TABLE saints_feasts.celebration (
    release_id text REFERENCES saints_feasts.release (id),
    id text,
    kind text NOT NULL,
    payload jsonb NOT NULL,
    PRIMARY KEY (release_id, id)
);

CREATE TABLE saints_feasts.celebration_text (
    release_id text,
    celebration_id text,
    lang text CHECK (lang IN ('en', 'es')),
    name text NOT NULL CHECK (btrim(name) <> ''),
    subtitle text NOT NULL CHECK (btrim(subtitle) <> ''),
    overview text NOT NULL CHECK (btrim(overview) <> ''),
    significance text NOT NULL CHECK (btrim(significance) <> ''),
    reflection text NOT NULL CHECK (btrim(reflection) <> ''),
    PRIMARY KEY (release_id, celebration_id, lang),
    FOREIGN KEY (release_id, celebration_id) REFERENCES saints_feasts.celebration (release_id, id)
);

CREATE TABLE saints_feasts.celebration_source (
    release_id text,
    celebration_id text,
    namespace text,
    source_key text,
    PRIMARY KEY (release_id, celebration_id, namespace, source_key),
    FOREIGN KEY (release_id, celebration_id) REFERENCES saints_feasts.celebration (release_id, id),
    FOREIGN KEY (release_id, namespace, source_key) REFERENCES saints_feasts.source
);

CREATE TABLE saints_feasts.entity (
    release_id text REFERENCES saints_feasts.release (id),
    id text,
    kind text NOT NULL,
    biography_id text,
    identity_status text NOT NULL,
    payload jsonb NOT NULL,
    PRIMARY KEY (release_id, id),
    CHECK (split_part(id, ':', 1) = kind AND split_part(id, ':', 2) <> ''),
    CHECK (identity_status <> 'identity_stub_only' OR biography_id IS NULL),
    FOREIGN KEY (release_id, biography_id) REFERENCES saints_feasts.celebration (release_id, id)
);

CREATE TABLE saints_feasts.entity_name (
    release_id text,
    entity_id text,
    lang text CHECK (lang IN ('en', 'es')),
    name text NOT NULL CHECK (btrim(name) <> ''),
    PRIMARY KEY (release_id, entity_id, lang),
    FOREIGN KEY (release_id, entity_id) REFERENCES saints_feasts.entity (release_id, id)
);

CREATE TABLE saints_feasts.celebration_entity (
    release_id text,
    celebration_id text,
    entity_id text,
    role text CHECK (role IN ('primary_subject', 'group_subject', 'honored_member',
                              'associated_subject', 'collective_subject')),
    PRIMARY KEY (release_id, celebration_id, entity_id, role),
    FOREIGN KEY (release_id, celebration_id) REFERENCES saints_feasts.celebration (release_id, id),
    FOREIGN KEY (release_id, entity_id) REFERENCES saints_feasts.entity (release_id, id)
);

CREATE INDEX celebration_entity_by_entity
    ON saints_feasts.celebration_entity (release_id, entity_id);

CREATE TABLE saints_feasts.saint_group (
    release_id text,
    entity_id text CHECK (split_part(entity_id, ':', 1) = 'saint_group'),
    source_celebration_id text NOT NULL,
    roster_status text NOT NULL,
    payload jsonb NOT NULL,
    PRIMARY KEY (release_id, entity_id),
    FOREIGN KEY (release_id, entity_id) REFERENCES saints_feasts.entity (release_id, id),
    FOREIGN KEY (release_id, source_celebration_id) REFERENCES saints_feasts.celebration (release_id, id)
);

CREATE TABLE saints_feasts.group_member (
    release_id text,
    group_id text,
    entity_id text,
    ordinal integer NOT NULL CHECK (ordinal > 0),
    PRIMARY KEY (release_id, group_id, entity_id),
    UNIQUE (release_id, group_id, ordinal),
    CHECK (group_id <> entity_id),
    FOREIGN KEY (release_id, group_id) REFERENCES saints_feasts.saint_group (release_id, entity_id),
    FOREIGN KEY (release_id, entity_id) REFERENCES saints_feasts.entity (release_id, id)
);

CREATE TABLE saints_feasts.provider_celebration (
    release_id text,
    provider text,
    provider_id text,
    celebration_id text NOT NULL,
    PRIMARY KEY (release_id, provider, provider_id),
    UNIQUE (release_id, provider, provider_id, celebration_id),
    FOREIGN KEY (release_id, celebration_id) REFERENCES saints_feasts.celebration (release_id, id)
);

CREATE TABLE saints_feasts.scripture_candidate (
    release_id text,
    celebration_id text,
    ordinal integer CHECK (ordinal >= 0),
    review_status text NOT NULL,
    publication_state text NOT NULL,
    original_reference jsonb NOT NULL,
    payload jsonb NOT NULL,
    PRIMARY KEY (release_id, celebration_id, ordinal),
    CHECK (
        (review_status = 'candidate_retained_after_thematic_screen' AND publication_state = 'pending')
        OR (review_status IN ('boundary_adjustment_pending', 'resolver_fix_pending')
            AND publication_state = 'blocked')
    ),
    FOREIGN KEY (release_id, celebration_id) REFERENCES saints_feasts.celebration (release_id, id)
);

CREATE TABLE saints_feasts.calendar_day (
    release_id text REFERENCES saints_feasts.release (id),
    day date,
    PRIMARY KEY (release_id, day)
);

CREATE TABLE saints_feasts.calendar_raw (
    release_id text,
    day date,
    lang text CHECK (lang IN ('en', 'es')),
    payload jsonb NOT NULL,
    PRIMARY KEY (release_id, day, lang),
    FOREIGN KEY (release_id, day) REFERENCES saints_feasts.calendar_day
);

CREATE TABLE saints_feasts.occurrence (
    release_id text,
    day date,
    role text CHECK (role IN ('primary', 'optional', 'remembered')),
    position integer CHECK (position >= 0 AND (role <> 'primary' OR position = 0)),
    provider text NOT NULL,
    provider_id text NOT NULL,
    celebration_id text,
    rank text,
    PRIMARY KEY (release_id, day, role, position),
    FOREIGN KEY (release_id, day) REFERENCES saints_feasts.calendar_day,
    FOREIGN KEY (release_id, provider, provider_id, celebration_id)
        REFERENCES saints_feasts.provider_celebration (release_id, provider, provider_id, celebration_id)
);

CREATE INDEX occurrence_by_celebration
    ON saints_feasts.occurrence (release_id, celebration_id, day);

CREATE TABLE saints_feasts.occurrence_text (
    release_id text,
    day date,
    role text,
    position integer,
    lang text CHECK (lang IN ('en', 'es')),
    name text NOT NULL CHECK (btrim(name) <> ''),
    payload jsonb NOT NULL,
    PRIMARY KEY (release_id, day, role, position, lang),
    FOREIGN KEY (release_id, day, role, position) REFERENCES saints_feasts.occurrence,
    FOREIGN KEY (release_id, day, lang) REFERENCES saints_feasts.calendar_raw
);

CREATE TABLE saints_feasts.calendar_operation (
    release_id text,
    day date,
    profile text,
    action text,
    target_id text,
    review_state text NOT NULL DEFAULT 'proposed' CHECK (review_state = 'proposed'),
    payload jsonb NOT NULL,
    PRIMARY KEY (release_id, day, profile, action, target_id),
    FOREIGN KEY (release_id, day) REFERENCES saints_feasts.calendar_day
);

CREATE TABLE saints_feasts.open_issue (
    release_id text REFERENCES saints_feasts.release (id),
    id text,
    status text NOT NULL,
    payload jsonb NOT NULL,
    PRIMARY KEY (release_id, id)
);

CREATE TABLE saints_feasts.handoff_record (
    release_id text REFERENCES saints_feasts.release (id),
    path text,
    payload jsonb NOT NULL,
    PRIMARY KEY (release_id, path)
);
