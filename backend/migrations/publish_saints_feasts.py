"""Private editorial review, sealing and separately authorized activation for Saints & Feasts."""
import argparse
import json
import os
from pathlib import Path
import sys
from typing import Literal
from zipfile import BadZipFile

from sqlalchemy import bindparam, create_engine, inspect, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.exc import SQLAlchemyError

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from migrations import import_saints_feasts as importer  # noqa: E402
from migrations.saints_feasts_handoff import digest, load_handoff  # noqa: E402
from saints_feasts.calendar import PROFILES, project_release  # noqa: E402
from saints_feasts.publication import Model, Label  # noqa: E402
from saints_feasts.release_review import Digest, Selection, make_snapshot, require  # noqa: E402

SCHEMA = 'saints_feasts_publication'
SCHEMA_SQL = Path(__file__).with_name('saints_feasts_publication.sql')
TABLES = ('release', 'calendar_day', 'active_release', 'workflow_schema', 'review_receipt',
          'activation_event')
VERSION = 1


class ReviewPlan(Model):
    contract_version: Literal[1]
    source_release: Digest
    revision_sha256: Digest
    target_id: Digest
    schema_sha256: Digest


class SealApproval(Model):
    decision: Literal['approve_snapshot']
    review: ReviewPlan
    approval_ref: Label


class ActivationPlan(Model):
    contract_version: Literal[1]
    target_id: Digest
    schema_sha256: Digest
    current_release: Digest | None
    requested_release: Digest | None
    previous_event: int | None


class ActivationAuthorization(Model):
    decision: Literal['approve_activation_change']
    plan: ActivationPlan
    approval_ref: Label


def hash_json(value):
    return digest(importer.canonical(value).encode())


def read_transaction(connection):
    connection.execute(text('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY'))
    connection.execute(text('SET LOCAL search_path TO pg_catalog'))


def lock_workflow(connection):
    connection.execute(text('SET LOCAL search_path TO pg_catalog'))
    connection.execute(text("SET LOCAL lock_timeout = '3s'"))
    accepted = connection.scalar(text('SELECT pg_try_advisory_xact_lock(:id)'), {'id': importer.LOCK_ID})
    require(accepted, 'Another Saints & Feasts database workflow is in progress')


def publication_exists(connection):
    return connection.scalar(text('SELECT EXISTS (SELECT FROM pg_namespace WHERE nspname = :schema)'),
                             {'schema': SCHEMA})


def publication_catalog(connection):
    catalog = importer.catalog_digest(connection, SCHEMA)
    functions = connection.execute(text("""
        SELECT p.proname, pg_get_functiondef(p.oid) FROM pg_proc p
        JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = :schema AND p.prokind = 'f' ORDER BY 1, 2
    """), {'schema': SCHEMA})
    return hash_json([catalog, [list(row) for row in functions]])


def verify_publication(connection, schema_sql):
    tables = set(inspect(connection).get_table_names(schema=SCHEMA))
    require(tables == set(TABLES), 'Unexpected publication schema tables')
    marker = connection.execute(text("""
        SELECT definition_sha256, catalog_sha256 FROM saints_feasts_publication.workflow_schema
    """)).one_or_none()
    require(marker == (digest(schema_sql), publication_catalog(connection)),
            'Publication schema differs from the workflow definition')


def install_publication(connection, schema_sql):
    connection.exec_driver_sql(schema_sql.decode())
    connection.execute(text("""
        INSERT INTO saints_feasts_publication.workflow_schema (definition_sha256, catalog_sha256)
        VALUES (:ddl, :catalog)
    """), {'ddl': digest(schema_sql), 'catalog': publication_catalog(connection)})


def reviewed_snapshot(connection, selection, rows, schema_sql):
    importer.verify_schema(connection, importer.SCHEMA_FILE.read_bytes())
    importer.verify_rows(connection, selection.source_release, rows)
    if publication_exists(connection):
        verify_publication(connection, schema_sql)
    target, _ = importer.db_identity(connection)
    projection = project_release(connection, selection.source_release)
    snapshot = make_snapshot(selection, rows, projection)
    plan = ReviewPlan(contract_version=VERSION, source_release=selection.source_release,
                      revision_sha256=hash_json(snapshot), target_id=target,
                      schema_sha256=digest(schema_sql))
    return plan, snapshot


def prepare_review(engine, archive, selection):
    importer.check_postgres(engine)
    _, rows = load_handoff(archive, selection.source_release)
    schema_sql = SCHEMA_SQL.read_bytes()
    with engine.begin() as connection:
        read_transaction(connection)
        plan, snapshot = reviewed_snapshot(connection, selection, rows, schema_sql)
    return {
        'state': 'pending_editorial_review',
        'plan': plan.model_dump(mode='json'),
        'summary': {
            'months': selection.months,
            'celebrations': len(snapshot['directory']['celebrations']),
            'identities': len(snapshot['directory']['identities']),
            'localized_calendar_days': len(snapshot['calendar']),
            'calendar_operations': len(selection.calendar_operations),
        },
        'snapshot': snapshot,
    }


def insert_snapshot(connection, approval, snapshot):
    release_id = approval.review.revision_sha256
    connection.execute(text("""
        INSERT INTO saints_feasts_publication.release (id, directory) VALUES (:id, :directory)
    """).bindparams(json_parameter('directory')), {'id': release_id, 'directory': snapshot['directory']})
    connection.execute(text("""
        INSERT INTO saints_feasts_publication.calendar_day (release_id, profile, day, lang, payload)
        VALUES (:release_id, :profile, :day, :lang, :payload)
    """).bindparams(json_parameter('payload')), [
        dict(release_id=release_id, **row) for row in snapshot['calendar']
    ])
    connection.execute(text("""
        INSERT INTO saints_feasts_publication.review_receipt (release_id, approval, selection)
        VALUES (:id, :approval, :selection)
    """).bindparams(json_parameter('approval'), json_parameter('selection')),
        {'id': release_id, 'approval': approval.model_dump(mode='json'),
         'selection': snapshot['selection']})
    connection.execute(text("""
        UPDATE saints_feasts_publication.release SET approval_ref = :ref WHERE id = :id
    """), {'id': release_id, 'ref': approval.approval_ref})


def json_parameter(name):
    return bindparam(name, type_=JSONB)


def verified_receipt(connection, release_id):
    receipt = connection.execute(text("""
        SELECT active.directory, active.approval_ref, receipt.approval, receipt.selection
        FROM saints_feasts_publication.release AS active
        JOIN saints_feasts_publication.review_receipt AS receipt ON receipt.release_id = active.id
        WHERE active.id = :id AND active.approved
    """), {'id': release_id}).mappings().one_or_none()
    require(receipt is not None, 'Requested release has no sealed workflow receipt')
    approval = SealApproval.model_validate(receipt['approval'])
    selection = Selection.model_validate(receipt['selection'])
    days = connection.execute(text("""
        SELECT profile, day, lang, payload FROM saints_feasts_publication.calendar_day
        WHERE release_id = :id ORDER BY profile, day, lang
    """), {'id': release_id}).mappings()
    snapshot = {
        'contract_version': VERSION,
        'selection': selection.model_dump(mode='json'),
        'profiles': list(PROFILES),
        'directory': receipt['directory'],
        'calendar': [dict(row, day=row['day'].isoformat()) for row in days],
    }
    target, _ = importer.db_identity(connection)
    require(approval.review.revision_sha256 == release_id == hash_json(snapshot)
            and approval.review.source_release == selection.source_release
            and approval.review.target_id == target
            and approval.review.schema_sha256 == digest(SCHEMA_SQL.read_bytes())
            and approval.approval_ref == receipt['approval_ref'],
            'Sealed release differs from its approval receipt')
    return approval


def seal_release(engine, archive, selection, approval):
    """Materialize only the exact review approved for this database. Leave the pointer alone."""
    importer.check_postgres(engine)
    _, rows = load_handoff(archive, selection.source_release)
    schema_sql = SCHEMA_SQL.read_bytes()
    with engine.begin() as connection:
        lock_workflow(connection)
        locked_tables = ', '.join(f'{importer.SCHEMA}.{name}' for name in importer.TABLES)
        connection.execute(text(f'LOCK TABLE {locked_tables} IN SHARE MODE'))
        plan, snapshot = reviewed_snapshot(connection, selection, rows, schema_sql)
        require(plan == approval.review, 'Approval differs from the current review or database target')
        if not publication_exists(connection):
            install_publication(connection, schema_sql)
        previous = connection.scalar(text("""
            SELECT id FROM saints_feasts_publication.release WHERE id = :id
        """), {'id': plan.revision_sha256})
        if previous:
            require(verified_receipt(connection, previous) == approval,
                    'Release already sealed with a different approval receipt')
            return 'already_sealed'
        insert_snapshot(connection, approval, snapshot)
        verified_receipt(connection, plan.revision_sha256)
        return 'sealed_inactive'


def active_pointer(connection):
    return connection.scalar(text('SELECT release_id FROM saints_feasts_publication.active_release'))


def last_event(connection):
    return connection.execute(text("""
        SELECT id, approval_payload FROM saints_feasts_publication.activation_event ORDER BY id DESC LIMIT 1
    """)).mappings().one_or_none()


def activation_plan(connection, current, requested):
    schema_sql = SCHEMA_SQL.read_bytes()
    verify_publication(connection, schema_sql)
    require(active_pointer(connection) == current, 'Active pointer differs from the expected release')
    require(current != requested, 'Requested activation would not change the pointer')
    if requested:
        verified_receipt(connection, requested)
    event = last_event(connection)
    target, _ = importer.db_identity(connection)
    return ActivationPlan(contract_version=VERSION, target_id=target,
                          schema_sha256=digest(schema_sql), current_release=current,
                          requested_release=requested, previous_event=event['id'] if event else None)


def prepare_activation(engine, current, requested):
    importer.check_postgres(engine)
    with engine.begin() as connection:
        read_transaction(connection)
        return activation_plan(connection, current, requested)


def change_activation(engine, authorization):
    """Perform one explicitly authorized pointer change, including rollback or deactivation."""
    importer.check_postgres(engine)
    plan = authorization.plan
    with engine.begin() as connection:
        lock_workflow(connection)
        # Synchronize with other writers to the pointer/ledger, even outside this CLI.
        connection.execute(text("""
            LOCK TABLE saints_feasts_publication.active_release,
                       saints_feasts_publication.activation_event IN SHARE ROW EXCLUSIVE MODE
        """))
        verify_publication(connection, SCHEMA_SQL.read_bytes())
        target, _ = importer.db_identity(connection)
        require(target == plan.target_id and plan.schema_sha256 == digest(SCHEMA_SQL.read_bytes()),
                'Activation authorization is for a different database or schema')
        last = last_event(connection)
        if (last and last['approval_payload'] == authorization.model_dump(mode='json')
                and active_pointer(connection) == plan.requested_release):
            return 'already_applied'
        current = activation_plan(connection, plan.current_release, plan.requested_release)
        require(current == plan, 'Activation authorization is stale')
        if plan.requested_release:
            connection.execute(text("""
                INSERT INTO saints_feasts_publication.active_release (release_id) VALUES (:release)
                ON CONFLICT (singleton) DO UPDATE SET release_id = excluded.release_id
            """), {'release': plan.requested_release})
        else:
            connection.execute(text('DELETE FROM saints_feasts_publication.active_release'))
        connection.execute(text("""
            INSERT INTO saints_feasts_publication.activation_event (approval_payload) VALUES (:authorization)
        """).bindparams(json_parameter('authorization')),
            {'authorization': authorization.model_dump(mode='json')})
        return 'activation_changed'


def write_private(path, data):
    # Review and transition plans are operator files, not application assets.
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, 'w', encoding='utf-8') as output:
        json.dump(data, output, ensure_ascii=False, indent=2)
        output.write('\n')


def release_arg(value):
    if value == 'none':
        return None
    if len(value) != 64 or any(char not in '0123456789abcdef' for char in value):
        raise argparse.ArgumentTypeError('Expected an exact release SHA-256 or "none"')
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    prepare = commands.add_parser('prepare', help='Write the private artifact for editorial review')
    seal = commands.add_parser('seal', help='Materialize a reviewed snapshot without activating it')
    for command in (prepare, seal):
        command.add_argument('archive', type=Path)
        command.add_argument('selection', type=Path)
    prepare.add_argument('--write-review', type=Path, required=True)
    seal.add_argument('--approval', type=Path, required=True)
    change = commands.add_parser('plan-activation', help='Describe a proposed pointer change')
    change.add_argument('--from', dest='current', type=release_arg, required=True)
    change.add_argument('--to', dest='requested', type=release_arg, required=True)
    change.add_argument('--write-plan', type=Path, required=True)
    apply = commands.add_parser('apply-activation', help='Apply a separately authorized pointer change')
    apply.add_argument('--authorization', type=Path, required=True)
    args = parser.parse_args()
    database_url = os.environ.get('SAINTS_FEASTS_DATABASE_URL')
    if not database_url:
        parser.error('Set SAINTS_FEASTS_DATABASE_URL explicitly.')
    try:
        engine = create_engine(database_url, hide_parameters=True)
        try:
            if args.command in ('prepare', 'seal'):
                selection = Selection.model_validate_json(args.selection.read_bytes())
            if args.command == 'prepare':
                packet = prepare_review(engine, args.archive, selection)
                write_private(args.write_review, packet)
                result = {'state': packet['state'], 'plan': packet['plan'], 'summary': packet['summary']}
            elif args.command == 'seal':
                approval = SealApproval.model_validate_json(args.approval.read_bytes())
                result = {'result': seal_release(engine, args.archive, selection, approval)}
            elif args.command == 'plan-activation':
                planned = prepare_activation(engine, args.current, args.requested)
                result = planned.model_dump(mode='json')
                write_private(args.write_plan, result)
            else:
                authorization = ActivationAuthorization.model_validate_json(args.authorization.read_bytes())
                result = {'result': change_activation(engine, authorization)}
            print(json.dumps(result, indent=2))
        finally:
            engine.dispose()
    except (OSError, BadZipFile, ValueError, KeyError, SQLAlchemyError) as error:
        parser.exit(1, f'Saints & Feasts publication stopped: {error}\n')


if __name__ == '__main__':
    main()
