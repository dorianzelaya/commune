"""Plan or apply a private Saints & Feasts draft import on PostgreSQL.

Set SAINTS_FEASTS_DATABASE_URL to the intended disposable PostgreSQL database.
Run with --archive-sha256 and --write-plan to prepare a read-only review.
Pass that plan to --apply only after reviewing the target and record counts.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from zipfile import BadZipFile

from sqlalchemy import MetaData, Table, create_engine, inspect, select, text
from sqlalchemy.exc import SQLAlchemyError

if __package__:
    from .saints_feasts_handoff import digest, load_handoff
else:
    from saints_feasts_handoff import digest, load_handoff

SCHEMA = 'saints_feasts'
VERSION = 1
LOCK_ID = 61133751629476301
SCHEMA_FILE = Path(__file__).with_name('saints_feasts_schema.sql')
CHILD_TABLES = (
    'source', 'celebration', 'celebration_text', 'celebration_source',
    'entity', 'entity_name', 'celebration_entity', 'saint_group', 'group_member',
    'provider_celebration', 'scripture_candidate', 'calendar_day', 'calendar_raw',
    'occurrence', 'occurrence_text', 'calendar_operation', 'open_issue', 'handoff_record',
)
TABLES = ('schema_version', 'release', *CHILD_TABLES)
RETRY_FIELDS = ('schema_version', 'schema_sha256', 'archive_sha256', 'database',
                'target_id', 'counts', 'held_scripture')


class Refused(ValueError):
    """The approved plan no longer describes this import."""


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'),
                      default=lambda value: value.isoformat())


def db_identity(connection):
    database = connection.execute(text("""
        SELECT current_database(), current_user, current_setting('server_version_num'),
               (SELECT oid FROM pg_database WHERE datname = current_database()),
               inet_server_addr()::text, inet_server_port()
    """)).one()
    endpoint = connection.engine.url.set(password='').render_as_string()
    return digest(canonical([endpoint, *database]).encode()), database[0]


def catalog_digest(connection, schema=SCHEMA):
    # Compare the installed structure to the importer's registered snapshot.
    # Search path is fixed so PostgreSQL renders object definitions consistently.
    objects = connection.execute(text("""
        SELECT c.relname, 'column', a.attname,
               concat_ws('|', format_type(a.atttypid, a.atttypmod), a.attnotnull,
                         a.attidentity, a.attgenerated, pg_get_expr(d.adbin, d.adrelid))
          FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
          JOIN pg_attribute a ON a.attrelid = c.oid
          LEFT JOIN pg_attrdef d ON d.adrelid = c.oid AND d.adnum = a.attnum
         WHERE n.nspname = :schema AND c.relkind = 'r'
           AND a.attnum > 0 AND NOT a.attisdropped
        UNION ALL
        SELECT c.relname, 'constraint', p.conname, pg_get_constraintdef(p.oid)
          FROM pg_constraint p JOIN pg_class c ON c.oid = p.conrelid
          JOIN pg_namespace n ON n.oid = c.relnamespace
         WHERE n.nspname = :schema
        UNION ALL
        SELECT tablename, 'index', indexname, indexdef FROM pg_indexes
         WHERE schemaname = :schema
        UNION ALL
        SELECT c.relname, 'trigger', t.tgname, concat(t.tgenabled, '|', pg_get_triggerdef(t.oid))
          FROM pg_trigger t JOIN pg_class c ON c.oid = t.tgrelid
          JOIN pg_namespace n ON n.oid = c.relnamespace
         WHERE n.nspname = :schema AND NOT t.tgisinternal
        ORDER BY 1, 2, 3, 4
    """), {'schema': schema})
    return digest(canonical([list(row) for row in objects]).encode())


def installed(connection):
    return connection.scalar(text(
        "SELECT EXISTS (SELECT 1 FROM pg_namespace WHERE nspname = 'saints_feasts')"))


def verify_schema(connection, schema_sql):
    tables = set(inspect(connection).get_table_names(schema=SCHEMA))
    if tables != set(TABLES):
        raise Refused('Unexpected Saints & Feasts tables. Review the schema before importing.')
    marker = connection.execute(text("""
        SELECT version, schema_digest, catalog_digest FROM saints_feasts.schema_version
    """)).one_or_none()
    expected = (VERSION, digest(schema_sql), catalog_digest(connection))
    if marker != expected:
        raise Refused('Saints & Feasts schema version or definition differs from this importer.')


def fingerprint(connection, target_id, exists):
    hashed = sha256(target_id.encode())
    if exists:
        for table in TABLES:
            hashed.update(f'\n{table}\n'.encode())
            # The interpolated table names are fixed importer constants.
            result = connection.execute(text(
                f'SELECT to_jsonb(record)::text FROM {SCHEMA}.{table} AS record ORDER BY 1'))
            for row_json in result.scalars():
                hashed.update(row_json.encode())
                hashed.update(b'\n')
    return hashed.hexdigest()


def existing_release(connection, release_id, exists):
    return exists and connection.scalar(text(
        'SELECT state FROM saints_feasts.release WHERE id = :release'), {'release': release_id})


def describe(connection, release_id, rows, schema_sql):
    target_id, name = db_identity(connection)
    exists = installed(connection)
    if exists:
        verify_schema(connection, schema_sql)
    state = existing_release(connection, release_id, exists)
    if state:
        verify_rows(connection, release_id, rows)
    return {
        'schema_version': VERSION,
        'schema_sha256': digest(schema_sql),
        'archive_sha256': release_id,
        'database': name,
        'target_id': target_id,
        'target_fingerprint': fingerprint(connection, target_id, exists),
        'action': 'already_imported' if state else 'insert_draft',
        'install_schema': not exists,
        'counts': {name: len(rows[name]) for name in CHILD_TABLES},
        'held_scripture': sum(row['publication_state'] == 'blocked'
                              for row in rows['scripture_candidate']),
    }


def verify_rows(connection, release_id, rows, metadata=None):
    if metadata is None:
        metadata = MetaData()
    for name in CHILD_TABLES:
        table = Table(name, metadata, schema=SCHEMA, autoload_with=connection)
        columns = rows[name][0].keys()
        stored = connection.execute(
            select(*(table.c[column] for column in columns)).where(table.c.release_id == release_id)
        ).mappings()
        if sorted(canonical(dict(record)) for record in stored) != sorted(
                canonical(record) for record in rows[name]):
            raise Refused(f'Stored draft differs from the archive in {name}.')


def create_draft(connection, release_id, rows):
    connection.execute(text('INSERT INTO saints_feasts.release (id) VALUES (:id)'),
                       {'id': release_id})
    metadata = MetaData()
    for name in CHILD_TABLES:
        table = Table(name, metadata, schema=SCHEMA, autoload_with=connection)
        connection.execute(table.insert(), [dict(release_id=release_id, **row) for row in rows[name]])
    verify_rows(connection, release_id, rows, metadata)


def check_postgres(engine):
    if engine.dialect.name != 'postgresql':
        raise Refused('Saints & Feasts draft imports require PostgreSQL.')


def plan_import(engine, archive, expected_digest):
    check_postgres(engine)
    release_id, rows = load_handoff(archive, expected_digest)
    schema_sql = SCHEMA_FILE.read_bytes()
    with engine.begin() as connection:
        connection.execute(text('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY'))
        connection.execute(text('SET LOCAL search_path TO pg_catalog'))
        return describe(connection, release_id, rows, schema_sql)


def apply_import(engine, archive, approved):
    check_postgres(engine)
    release_id, rows = load_handoff(archive, approved['archive_sha256'])
    schema_sql = SCHEMA_FILE.read_bytes()
    with engine.begin() as connection:
        connection.execute(text('SET LOCAL search_path TO pg_catalog'))
        connection.execute(text("SET LOCAL lock_timeout = '3s'"))
        if not connection.scalar(text('SELECT pg_try_advisory_xact_lock(:key)'), {'key': LOCK_ID}):
            raise Refused('Another Saints & Feasts import is in progress.')
        if installed(connection):
            # Stabilize the fingerprint against writers outside this importer too.
            verify_schema(connection, schema_sql)
            tables = ', '.join(f'{SCHEMA}.{table}' for table in TABLES)
            connection.execute(text(f'LOCK TABLE {tables} IN SHARE ROW EXCLUSIVE MODE'))
        plan = describe(connection, release_id, rows, schema_sql)
        if plan['action'] == 'already_imported' and all(
                plan[field] == approved.get(field) for field in RETRY_FIELDS):
            # describe() verified every stored row. A retry needs no writes.
            return 'already_imported'
        if plan != approved:
            raise Refused('Approved plan differs from the current archive, schema or database state.')
        if plan['install_schema']:
            # The migration file is checked-in SQL. All DDL and rows share this transaction.
            connection.exec_driver_sql(schema_sql.decode())
            connection.execute(text("""
                INSERT INTO saints_feasts.schema_version (version, schema_digest, catalog_digest)
                VALUES (:version, :schema_digest, :catalog_digest)
            """), {'version': VERSION, 'schema_digest': digest(schema_sql),
                   'catalog_digest': catalog_digest(connection)})
        create_draft(connection, release_id, rows)
        return 'draft_imported'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--archive-sha256', help='Expected SHA-256 for a read-only plan')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--write-plan', type=Path)
    mode.add_argument('--apply', type=Path, metavar='APPROVED_PLAN')
    args = parser.parse_args()
    if bool(args.archive_sha256) != bool(args.write_plan):
        parser.error('--archive-sha256 is required with --write-plan only.')
    database_url = os.environ.get('SAINTS_FEASTS_DATABASE_URL')
    if not database_url:
        parser.error('Set SAINTS_FEASTS_DATABASE_URL explicitly.')
    try:
        engine = create_engine(database_url, hide_parameters=True)
        try:
            if args.write_plan:
                result = plan_import(engine, args.archive, args.archive_sha256)
                args.write_plan.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
            else:
                approved = json.loads(args.apply.read_text(encoding='utf-8'))
                result = {'result': apply_import(engine, args.archive, approved)}
            print(json.dumps(result, indent=2))
        finally:
            engine.dispose()
    except (OSError, BadZipFile, TypeError, ValueError,
            KeyError, SQLAlchemyError) as error:
        parser.exit(1, f'Saints & Feasts import stopped: {error}\n')


if __name__ == '__main__':
    main()
