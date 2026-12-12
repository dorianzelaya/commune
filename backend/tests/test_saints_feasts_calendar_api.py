"""Calendar projection and approved-only Saints & Feasts route tests."""
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import date
import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import get_db
from migrations import import_saints_feasts as importer
from migrations.saints_feasts_handoff import load_handoff
from routers import saints_feasts_routes as routes
from saints_feasts.calendar import (
    InvalidCalendar, MANIFEST_PATH, SUNDAY, THURSDAY, honolulu_obligation_dates,
    project_calendar, project_release,
)
from saints_feasts.publication import public_calendar_day
from test_saints_feasts_import import ARCHIVE_SHA256, archive, pg  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]
PUBLICATION_SQL = ROOT / 'migrations/saints_feasts_publication.sql'
RELEASE, SECOND = '1' * 64, '2' * 64


@pytest.fixture(scope='module')
def calendar_input(archive):
    release, rows = load_handoff(archive, ARCHIVE_SHA256)
    manifest = next(row['payload'] for row in rows['handoff_record'] if row['path'] == MANIFEST_PATH)
    raw_days = defaultdict(dict)
    for row in rows['calendar_raw']:
        raw_days[row['day'].isoformat()][row['lang']] = row['payload']
    provider = {row['provider_id']: row['celebration_id'] for row in rows['provider_celebration']}
    operations = [row['payload'] for row in rows['calendar_operation']]
    return release, raw_days, provider, manifest, operations


@pytest.fixture(scope='module')
def projections(calendar_input):
    return {(day['profile'], day['date'], day['lang']): day
            for day in project_calendar(*calendar_input)}


def test_national_profiles_cover_every_date_and_match_obligation_totals(projections, calendar_input):
    assert len(projections) == 4384
    assert Counter((profile, lang) for profile, _, lang in projections) == {
        (profile, lang): 1096 for profile in (SUNDAY, THURSDAY) for lang in ('en', 'es')
    }
    for profile, total in ((SUNDAY, 167), (THURSDAY, 170)):
        for lang in ('en', 'es'):
            days = [day for (p, _, l), day in projections.items() if p == profile and l == lang]
            assert sum(day['obligation']['sunday'] for day in days) == 157
            assert sum(day['obligation']['general'] for day in days) == total
            assert projections[profile, '2028-02-29', lang]['date'] == '2028-02-29'
    honolulu = honolulu_obligation_dates(calendar_input[3])
    assert len(honolulu) == 54
    assert {day for day in honolulu if date.fromisoformat(day).weekday() != 6} == {
        '2026-12-08', '2026-12-25'
    }


def test_ascension_replaces_the_entire_record_and_keeps_other_observances(projections, calendar_input):
    manifest = calendar_input[3]
    dates = manifest['ascension_profiles']['thursday']['dates']
    modified = set()
    for lang in ('en', 'es'):
        modified.update(day for profile, day, l in projections if profile == THURSDAY and l == lang
                        and projections[THURSDAY, day, lang]['occurrences']
                        != projections[SUNDAY, day, lang]['occurrences'])
        for rule in dates:
            day = rule['date']
            projected = projections[THURSDAY, day, lang]
            assert projected['occurrences'][0]['provider_id'] == rule['thursday_profile_id']
            assert [choice['references'][0]['lectionary'] for choice in projected['reading_choices']
                    ] == rule['reading_sets'][lang]
            assert not projected['occurrences'][1:]
    assert modified == {rule['date'] for rule in dates}


def test_national_operations_preserve_raw_primary_and_readings(calendar_input, projections):
    release, raw_days, provider, manifest, operations = calendar_input
    before = deepcopy(raw_days)
    assert project_calendar(release, raw_days, provider, manifest, operations)
    assert raw_days == before
    for profile in (SUNDAY, THURSDAY):
        for lang in ('en', 'es'):
            days = [day for (p, _, l), day in projections.items() if p == profile and l == lang]
            assert sum(o['role'] == 'restricted' for day in days for o in day['occurrences']) == 42
            assert sum(o['celebration_id'] == 'commune:bvm-on-saturday'
                       for day in days for o in day['occurrences']) == 62
            assert all(o['celebration_id'] != 'commune:bvm-on-saturday'
                       for o in projections[profile, '2028-01-22', lang]['occurrences'])
            for operation in operations:
                day = operation['date']
                projected = projections[profile, day, lang]
                raw = raw_days[day][lang]
                assert projected['occurrences'][0]['provider_id'] == raw['id']
                assert projected['colors'] == raw['colors']
                assert [reading for choice in projected['reading_choices']
                        for reading in choice.get('references', [])] == raw['readings']
                if operation['action'] == 'suppress_optional_celebration':
                    assert all(o['provider_id'] != operation['target_id'] for o in projected['occurrences'])


def test_stale_spanish_preconditions_refuse_the_projection(calendar_input):
    release, raw_days, provider, manifest, operations = calendar_input
    raw_days = deepcopy(raw_days)
    raw_days['2026-02-21']['es']['optional'].clear()
    with pytest.raises(InvalidCalendar, match='2026-02-21/es'):
        project_calendar(release, raw_days, provider, manifest, operations)


def test_rites_are_separate_and_unresolved_readings_stay_unselected(projections):
    keys = []
    for (profile, day, lang), projected in projections.items():
        assert projected['selected_reading_key'] is None
        for choice in projected['reading_choices']:
            key = choice['key']
            assert key[:3] == (ARCHIVE_SHA256, profile, day)
            assert key[-2:] == (lang, 'provider_references')
            keys.append(key)
    assert len(keys) == len(set(keys))
    holy_thursday = projections[SUNDAY, '2026-04-02', 'en']['reading_choices']
    assert [(item['key'][3], item['lectionary']) for item in holy_thursday] == [
        ('chrism_mass', '260'), ('evening_mass_of_lords_supper', '39')
    ]
    passion, = projections[SUNDAY, '2026-04-03', 'en']['reading_choices']
    assert passion['rite']['is_mass'] is False
    daytime, vigil = projections[SUNDAY, '2026-04-04', 'en']['reading_choices']
    assert daytime['references'] == [] and daytime['rite']['no_daytime_mass']
    assert len(vigil['references'][0]['references']) == 9
    assert ' or ' in vigil['references'][0]['references'][0]
    all_souls, = projections[SUNDAY, '2026-11-02', 'es']['reading_choices']
    assert all_souls['allowed_groups'] == ['668', '1011-1016']
    assert all_souls['example']['publish_scripture_text'] is False
    alternate = projections[SUNDAY, '2028-05-21', 'en']['reading_choices'][-1]
    assert alternate['status'] == 'held'
    assert alternate['alternate']['printed_footnote_lectionary'] == '60'
    with pytest.raises(ValueError, match='absent or held'):
        public_calendar_day(projections[SUNDAY, '2028-05-21', 'en'], set(), {
            alternate['key']: 'Held alternate'
        })


def test_private_projection_reads_imported_draft_without_writing(archive, pg, projections):
    plan = importer.plan_import(pg, archive, ARCHIVE_SHA256)
    importer.apply_import(pg, archive, plan)
    before = importer.plan_import(pg, archive, ARCHIVE_SHA256)
    with pg.begin() as connection:
        connection.execute(text('SET TRANSACTION READ ONLY'))
        projected = project_release(connection, ARCHIVE_SHA256)
    assert {(row['profile'], row['date'], row['lang']): row for row in projected} == projections
    assert importer.plan_import(pg, archive, ARCHIVE_SHA256) == before


@pytest.fixture()
def client(pg, monkeypatch):
    monkeypatch.setenv('SAINTS_FEASTS_ENABLED', '1')
    app = FastAPI()
    app.include_router(routes.router)

    def session():
        with Session(pg) as db:
            yield db

    app.dependency_overrides[get_db] = session
    with TestClient(app) as client:
        yield client


CONTENT_PATHS = (
    '/search', '/identities/saint:mary', '/identities/saint_group:martyrs/members',
    '/celebrations/commune:bvm-on-saturday', '/calendar/day/2028-02-29',
    '/calendar/month/2028/2',
)


def get(client, path, **params):
    response = client.get(routes.PREFIX + path, params=params)
    assert response.headers['Cache-Control'] == 'no-store'
    return response


def test_api_fails_closed_with_a_real_draft_and_no_active_release(archive, pg, client):
    importer.apply_import(pg, archive, importer.plan_import(pg, archive, ARCHIVE_SHA256))
    # Both a missing approval store and an initialized but inactive one fail closed.
    for initialize in (False, True):
        if initialize:
            with pg.begin() as connection:
                connection.exec_driver_sql(PUBLICATION_SQL.read_text())
        assert get(client, '/status').json() == {
            'state': routes.UNAVAILABLE, 'api_version': 'v1', 'active_release_id': None
        }
        for path in CONTENT_PATHS:
            response = get(client, path, lang='es')
            assert response.status_code == 503 and response.json() == {'code': routes.UNAVAILABLE}
    assert get(client, '/search', preview='true').status_code == 422
    assert get(client, '/search', release_id=ARCHIVE_SHA256).status_code == 422
    response = client.get(routes.PREFIX + '/identities/saint%3Amary', headers={
        'X-Review': 'true', 'X-Release': ARCHIVE_SHA256, 'Authorization': 'Bearer draft'
    })
    assert response.status_code == 503
    assert response.json() == {'code': routes.UNAVAILABLE}


def fixture_directory():
    return {
        'identities': {
            'saint:mary': {
                'kind': 'saint', 'names': {'en': 'Mary', 'es': 'María'},
                'aliases': {'en': ['Our Lady'], 'es': ['Nuestra Señora']},
                'biography_id': 'commune:bvm-on-saturday',
            },
            'saint:agnes': {'kind': 'saint', 'names': {'en': 'Agnes', 'es': 'Inés'}},
            'saint_group:martyrs': {
                'kind': 'saint_group', 'names': {'en': 'Martyrs', 'es': 'Mártires'},
                'roster_status': 'approved_roster', 'members': ['saint:agnes', 'saint:unpublished'],
            },
        },
        'celebrations': {
            'commune:bvm-on-saturday': {
                'kind': 'marian_celebration',
                'text': {
                    'en': dict(name='Blessed Virgin Mary', subtitle='Subtitle', overview='Overview',
                               significance='Significance', reflection='Reflection'),
                    'es': dict(name='Bienaventurada Virgen María', subtitle='Subtítulo', overview='Resumen',
                               significance='Importancia', reflection='Reflexión', introduction='Introducción'),
                },
                'subjects': [{'id': 'saint:mary', 'role': 'primary_subject'}],
                'life_dates': {'en': {'birth': 'Example year'}, 'es': {'birth': 'Año de prueba'}},
                'prayer_ids': ['hail-holy-queen'],
            },
        },
    }


def add_approved_fixture(pg, projections, release):
    directory = fixture_directory()
    with pg.begin() as connection:
        connection.execute(text("""
            INSERT INTO saints_feasts_publication.release (id, directory)
            VALUES (:release, CAST(:directory AS jsonb))
        """), dict(release=release, directory=json.dumps(directory)))
        for (profile, day, lang), projection in projections.items():
            if not day.startswith('2028-02-'):
                continue
            payload = public_calendar_day(projection, directory['celebrations'], {}).model_dump(
                mode='json', exclude={'date'})
            if day == '2028-02-29':
                payload['occurrences'] += [
                    {'role': 'optional', 'position': 0, 'name': 'Fixture', 'rank': 'memorial',
                     'celebration_id': 'commune:bvm-on-saturday'},
                    {'role': 'remembered', 'position': 0, 'name': 'Fixture', 'rank': 'solemnity',
                     'celebration_id': 'commune:bvm-on-saturday'},
                ]
            connection.execute(text("""
                INSERT INTO saints_feasts_publication.calendar_day VALUES
                (:release, :profile, :day, :lang, CAST(:payload AS jsonb))
            """), dict(release=release, profile=profile, day=day, lang=lang,
                       payload=json.dumps(payload)))
        connection.execute(text("""
            UPDATE saints_feasts_publication.release SET approval_ref = 'local-test-only'
            WHERE id = :release
        """), {'release': release})
        connection.execute(text("""
            INSERT INTO saints_feasts_publication.active_release (release_id) VALUES (:release)
            ON CONFLICT (singleton) DO UPDATE SET release_id = excluded.release_id
        """), {'release': release})


def test_all_approved_endpoints_are_localized_and_release_scoped(archive, pg, client, projections, monkeypatch):
    importer.apply_import(pg, archive, importer.plan_import(pg, archive, ARCHIVE_SHA256))
    with pg.begin() as connection:
        connection.exec_driver_sql(PUBLICATION_SQL.read_text())
    add_approved_fixture(pg, projections, RELEASE)
    assert get(client, '/status').json()['active_release_id'] == RELEASE
    for lang in ('en', 'es'):
        for path in CONTENT_PATHS:
            response = get(client, path, lang=lang)
            assert response.status_code == 200, response.text
            assert response.json()['meta'] == dict(release_id=RELEASE, lang=lang, visibility='approved')
    assert get(client, '/search', lang='es', q='OUR LADY').json()['items'][0]['name'] == 'María'
    alias = get(client, '/search', editorial=True, lang='es', q='OUR LADY').json()
    assert [(item['type'], item['id'], item['matched_language']) for item in alias['items']] == [
        ('celebration', 'commune:bvm-on-saturday', 'en'),
    ]
    scoped = get(client, '/search', category='marian', lang='es', q='OUR LADY').json()
    assert [(item['id'], item['subtitle']) for item in scoped['items']] == [
        ('commune:bvm-on-saturday', 'Subtítulo'),
    ]
    assert get(client, '/search', category='saints', q='OUR LADY').json()['items'] == []
    profile = get(client, '/celebrations/commune:bvm-on-saturday', lang='es').json()
    assert profile['introduction'] == 'Introducción'
    assert profile['life_dates'] == {'birth': 'Año de prueba', 'death': None}
    assert profile['prayer_ids'] == ['hail-holy-queen']
    assert get(client, '/search', lang='en', q='ines').json()['items'][0]['name'] == 'Agnes'
    assert get(client, '/search', lang='en', q='zzzz').json()['items'] == []
    matches = get(client, '/search', scope='celebration', date='2028-02-29', role='optional',
                  rank='solemnity').json()['items']
    assert matches == []
    assert get(client, '/search', scope='celebration', date='2028-02-29', role='optional',
               rank='memorial').json()['total'] == 1
    members = get(client, '/identities/saint_group:martyrs/members', lang='es').json()
    assert members['total'] == 1 and members['items'][0]['name'] == 'Inés'
    assert get(client, '/identities/saint:missing').status_code == 404
    approved = get(client, '/celebrations/commune:bvm-on-saturday', lang='es').json()
    assert approved['reflection'] == 'Reflexión'
    assert approved['scripture'] == [] and approved['artwork'] == {'state': 'placeholder'}
    assert get(client, '/celebrations/angela-merici').status_code == 404
    assert get(client, '/calendar/day/2028-02-30').status_code == 422
    assert get(client, '/calendar/day/2029-02-01').status_code == 404
    assert get(client, '/calendar/day/2028-02-29', profile='honolulu').status_code == 422
    assert get(client, '/search', scope='identity', date='2028-02-29').status_code == 422
    assert len(get(client, '/calendar/month/2028/2', profile=THURSDAY).json()['days']) == 29

    page = get(client, '/search', limit=1).json()
    follow = dict(offset=page['next_offset'], limit=1, page_token=page['page_token'])
    assert get(client, '/search', **follow).status_code == 200
    assert get(client, '/search', **follow, lang='es').status_code == 409
    add_approved_fixture(pg, projections, SECOND)
    assert get(client, '/search', **follow).status_code == 409
    monkeypatch.setenv('SAINTS_FEASTS_ENABLED', '0')
    assert get(client, '/status').json()['active_release_id'] is None
    assert get(client, '/search').status_code == 503


def test_activation_requires_a_sealed_immutable_snapshot(pg, projections):
    with pg.begin() as connection:
        connection.exec_driver_sql(PUBLICATION_SQL.read_text())
        connection.execute(text("""
            INSERT INTO saints_feasts_publication.release (id, directory)
            VALUES (:release, '{}')
        """), {'release': SECOND})
    with pytest.raises(IntegrityError), pg.begin() as connection:
        connection.execute(text("""
            INSERT INTO saints_feasts_publication.active_release (release_id) VALUES (:release)
        """), {'release': SECOND})

    add_approved_fixture(pg, projections, RELEASE)
    for statement in (
        "UPDATE saints_feasts_publication.release SET directory = '{}' WHERE id = :id",
        "UPDATE saints_feasts_publication.release SET approval_ref = 'replaced' WHERE id = :id",
        "DELETE FROM saints_feasts_publication.calendar_day WHERE release_id = :id",
        "INSERT INTO saints_feasts_publication.calendar_day "
        "VALUES (:id, 'us_ascension_sunday', '2028-03-01', 'en', '{}')",
    ):
        with pytest.raises(IntegrityError), pg.begin() as connection:
            connection.execute(text(statement), {'id': RELEASE})



def test_secondary_saint_celebrations_link_only_to_approved_primary_biographies():
    from saints_feasts.publication import Directory

    def article(kind, en, es, subject='saint:joseph', role='primary_subject'):
        return dict(kind=kind, text={
            lang: dict(name=name, subtitle='Subtitle', overview='Overview',
                       significance='Significance', reflection='Reflection')
            for lang, name in [('en', en), ('es', es)]
        }, subjects=[dict(id=subject, role=role)])

    directory = Directory.model_validate({
        'identities': {'saint:joseph': dict(kind='saint',
            names={'en': 'Saint Joseph', 'es': 'San José'}, biography_id='joseph')},
        'celebrations': {
            'joseph': article('individual_saint', 'Saint Joseph', 'San José'),
            'joseph-worker': article('saint_related_celebration', 'Saint Joseph the Worker', 'San José Obrero'),
            'unrelated': article('christ_or_mystery', 'Other', 'Otro'),
        },
    })
    for lang, name in [('en', 'Saint Joseph'), ('es', 'San José')]:
        results = routes.editorial_search(routes.SearchQuery(lang=lang, category='saints'), directory)
        by_id = {item.id: item for item in results}
        assert set(by_id) == {'joseph', 'joseph-worker'}
        assert by_id['joseph'].primary_biographies == []
        assert [(link.id, link.name) for link in by_id['joseph-worker'].primary_biographies] == [('joseph', name)]
        assert routes.primary_biographies('unrelated', directory.celebrations['unrelated'], directory, lang) == []
    directory.celebrations.pop('joseph')
    assert routes.primary_biographies('joseph-worker', directory.celebrations['joseph-worker'], directory, 'en') == []
