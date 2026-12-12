"""Use SAINTS_FEASTS_TEST_ARCHIVE and a disposable PGTEST_URL for the draft smoke tests."""
import os
from pathlib import Path
from uuid import uuid4
from zipfile import ZipFile

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from migrations import import_saints_feasts as importer
from migrations.saints_feasts_handoff import InvalidHandoff, digest, load_handoff

ARCHIVE_SHA256 = '651eac853f609eae278758531e7426f38a58257b0a6435a867d63248dbc767a8'


@pytest.fixture(scope='module')
def archive():
    path = os.environ.get('SAINTS_FEASTS_TEST_ARCHIVE')
    if not path:
        pytest.skip('SAINTS_FEASTS_TEST_ARCHIVE must point to the final handoff ZIP')
    return Path(path)


@pytest.fixture()
def pg():
    url = os.environ.get('PGTEST_URL')
    if not url:
        pytest.skip('Set PGTEST_URL to a disposable PostgreSQL server')
    admin = create_engine(url, isolation_level='AUTOCOMMIT')
    database = 'commune_saints_test_' + uuid4().hex
    with admin.connect() as connection:
        connection.execute(text(f'CREATE DATABASE {database}'))
    engine = create_engine(admin.url.set(database=database))
    try:
        yield engine
    finally:
        engine.dispose()
        with admin.connect() as connection:
            connection.execute(text(f'DROP DATABASE {database}'))
        admin.dispose()


@pytest.fixture()
def second_revision(archive, tmp_path):
    # A differently packaged revision can coexist without touching the first.
    path = tmp_path / 'second.zip'
    path.write_bytes(archive.read_bytes())
    with ZipFile(path, 'a') as package:
        package.comment = b'second draft revision fixture'
    return path, digest(path.read_bytes())


def test_archive_requires_the_reviewed_digest(tmp_path):
    archive = tmp_path / 'archive.zip'
    archive.write_bytes(b'unreviewed bytes')
    with pytest.raises(InvalidHandoff, match='Archive SHA-256 differs'):
        load_handoff(archive, ARCHIVE_SHA256)


def test_file_manifest_rejects_modified_member(archive, tmp_path):
    modified = tmp_path / 'modified.zip'
    with ZipFile(archive) as original, ZipFile(modified, 'w') as replacement:
        for path in original.namelist():
            replacement.writestr(path, b'{}' if path == 'HANDOFF-INDEX.json' else original.read(path))
    with pytest.raises(InvalidHandoff, match='Checksum mismatch for HANDOFF-INDEX'):
        load_handoff(modified, digest(modified.read_bytes()))


def test_current_handoff_rows_preserve_the_two_languages_and_five_holds(archive):
    release, rows = load_handoff(archive, ARCHIVE_SHA256)
    assert release == ARCHIVE_SHA256
    assert len(rows['celebration']) == 264
    assert len(rows['celebration_text']) == 528
    assert len(rows['entity']) == 695
    assert len(rows['entity_name']) == 1390
    assert len(rows['celebration_entity']) == 745
    assert len(rows['group_member']) == 485
    assert len(rows['calendar_raw']) == 2192
    assert len(rows['occurrence']) == 1441
    assert len(rows['calendar_operation']) == 106
    assert sum(row['publication_state'] == 'blocked' for row in rows['scripture_candidate']) == 5
    assert [row['entity_id'] for row in rows['celebration_entity']
            if row['celebration_id'] == 'commune:bvm-on-saturday'] == ['saint:mary']
    assert any(row['celebration_id'] is None for row in rows['occurrence'])


def test_draft_import_repeat_and_other_revisions_leave_existing_data_intact(
        archive, second_revision, pg):
    with pg.begin() as connection:
        connection.execute(text('CREATE TABLE public.daily_content (sentinel text)'))
        connection.execute(text("INSERT INTO public.daily_content VALUES ('legacy reading')"))
    plan = importer.plan_import(pg, archive, ARCHIVE_SHA256)
    assert plan['action'] == 'insert_draft'
    assert plan['held_scripture'] == 5
    with pg.connect() as connection:
        assert not importer.installed(connection)
    assert importer.plan_import(pg, archive, ARCHIVE_SHA256) == plan
    assert importer.apply_import(pg, archive, plan) == 'draft_imported'
    repeating = importer.plan_import(pg, archive, ARCHIVE_SHA256)
    assert repeating['action'] == 'already_imported'
    assert importer.apply_import(pg, archive, plan) == 'already_imported'
    assert importer.apply_import(pg, archive, repeating) == 'already_imported'
    assert importer.plan_import(pg, archive, ARCHIVE_SHA256) == repeating

    other_archive, other_digest = second_revision
    other_plan = importer.plan_import(pg, other_archive, other_digest)
    assert importer.apply_import(pg, other_archive, other_plan) == 'draft_imported'
    # Re-reading the first release checks each original row against the archive.
    assert importer.plan_import(pg, archive, ARCHIVE_SHA256)['action'] == 'already_imported'
    with pg.connect() as connection:
        assert connection.scalar(text('SELECT sentinel FROM public.daily_content')) == 'legacy reading'
        assert connection.execute(text('SELECT state FROM saints_feasts.release')).scalars().all() == [
            'draft', 'draft'
        ]
        assert connection.scalar(text('SELECT count(*) FROM saints_feasts.celebration')) == 528
        assert not connection.scalar(text("""
            SELECT EXISTS (
                SELECT FROM pg_namespace n, aclexplode(coalesce(n.nspacl, acldefault('n', n.nspowner))) a
                WHERE n.nspname = 'saints_feasts' AND a.grantee = 0
            )
        """))


def test_failed_import_rolls_back_ddl_and_rows(archive, pg, monkeypatch):
    plan = importer.plan_import(pg, archive, ARCHIVE_SHA256)

    def fail_after_rows(connection, release_id, rows, metadata=None):
        assert connection.scalar(text('SELECT count(*) FROM saints_feasts.open_issue')) == 11
        connection.execute(text("""
            UPDATE saints_feasts.release SET state = 'active' WHERE id = :release
        """), {'release': release_id})

    with monkeypatch.context() as patch:
        patch.setattr(importer, 'verify_rows', fail_after_rows)
        with pytest.raises(IntegrityError):
            importer.apply_import(pg, archive, plan)
    assert importer.plan_import(pg, archive, ARCHIVE_SHA256) == plan
    assert importer.apply_import(pg, archive, plan) == 'draft_imported'


def test_stale_plan_and_competing_writer_are_refused(archive, second_revision, pg):
    plan = importer.plan_import(pg, archive, ARCHIVE_SHA256)
    with pg.begin() as connection:
        connection.execute(text('SELECT pg_advisory_xact_lock(:key)'), {'key': importer.LOCK_ID})
        with pytest.raises(importer.Refused, match='Another Saints & Feasts import'):
            importer.apply_import(pg, archive, plan)
    other_archive, other_digest = second_revision
    stale = importer.plan_import(pg, other_archive, other_digest)
    assert importer.apply_import(pg, archive, plan) == 'draft_imported'
    with pytest.raises(importer.Refused, match='Approved plan differs'):
        importer.apply_import(pg, other_archive, stale)
    with pg.connect() as connection:
        assert connection.scalar(text('SELECT count(*) FROM saints_feasts.release')) == 1


@pytest.mark.parametrize('statement', [
    "UPDATE saints_feasts.release SET state = 'approved'",
    "UPDATE saints_feasts.scripture_candidate SET publication_state = 'approved'",
    "UPDATE saints_feasts.celebration_entity SET entity_id = 'saint:unknown' "
    "WHERE celebration_id = 'commune:bvm-on-saturday'",
    "INSERT INTO saints_feasts.entity SELECT * FROM saints_feasts.entity WHERE id = 'saint:mary'",
])
def test_constraints_refuse_publication_or_broken_identity_links(archive, pg, statement):
    plan = importer.plan_import(pg, archive, ARCHIVE_SHA256)
    importer.apply_import(pg, archive, plan)
    before = importer.plan_import(pg, archive, ARCHIVE_SHA256)
    with pytest.raises(IntegrityError), pg.begin() as connection:
        connection.execute(text(statement))
    assert importer.plan_import(pg, archive, ARCHIVE_SHA256) == before


def test_schema_drift_is_refused(archive, pg):
    plan = importer.plan_import(pg, archive, ARCHIVE_SHA256)
    importer.apply_import(pg, archive, plan)
    with pg.begin() as connection:
        connection.execute(text('ALTER TABLE saints_feasts.entity ADD COLUMN unexpected int'))
    with pytest.raises(importer.Refused, match='schema version or definition differs'):
        importer.plan_import(pg, archive, ARCHIVE_SHA256)
