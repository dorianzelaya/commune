"""Editorial review and pointer changes against disposable PostgreSQL."""
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from migrations import import_saints_feasts as importer
from migrations import publish_saints_feasts as publisher
from saints_feasts.release_review import InvalidReview, Selection
from test_saints_feasts_calendar_api import client, get  # noqa: F401
from test_saints_feasts_import import archive, pg, ARCHIVE_SHA256  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
SELECTION = ROOT / 'docs/saints-feasts-december-2026-review-selection.json'


@pytest.fixture()
def drafted(archive, pg):
    importer.apply_import(pg, archive, importer.plan_import(pg, archive, ARCHIVE_SHA256))
    return Selection.model_validate_json(SELECTION.read_bytes())


def rehearsal_approval(review, ref='disposable-editorial-fixture'):
    return publisher.SealApproval(decision='approve_snapshot', review=review['plan'], approval_ref=ref)


def rehearsal_activation(plan, ref='disposable-activation-fixture'):
    return publisher.ActivationAuthorization(decision='approve_activation_change', plan=plan,
                                             approval_ref=ref)


def test_real_december_review_stays_private_and_contains_only_selected_records(archive, pg, drafted):
    before = importer.plan_import(pg, archive, ARCHIVE_SHA256)
    packet = publisher.prepare_review(pg, archive, drafted)
    assert packet['state'] == 'pending_editorial_review'
    assert packet['summary'] == {
        'months': ['2026-12'], 'celebrations': 6, 'identities': 5,
        'localized_calendar_days': 124, 'calendar_operations': 4,
    }
    assert packet['plan']['revision_sha256'] == publisher.hash_json(packet['snapshot'])
    snapshot = packet['snapshot']
    celebrations = snapshot['directory']['celebrations']
    assert celebrations.keys() == drafted.celebrations.keys()
    assert celebrations['damasus-i']['text']['es']['name']
    assert all('scripture' not in item and 'artwork' not in item for item in celebrations.values())
    assert all('aliases' not in item and 'papacy_record_key' not in item
               and 'patronages' not in item and 'members' not in item
               for item in snapshot['directory']['identities'].values())
    assert not any(row['payload']['reading_options'] for row in snapshot['calendar'])
    dec31 = next(item['payload'] for item in snapshot['calendar'] if item['day'] == '2026-12-31')
    assert [item['role'] for item in dec31['occurrences']] == ['primary', 'restricted']
    assert dec31['occurrences'][-1]['celebration_id'] is None
    assert importer.plan_import(pg, archive, ARCHIVE_SHA256) == before
    with pg.connect() as connection:
        assert not publisher.publication_exists(connection)


def test_review_requires_exact_calendar_operations_and_subject_links(archive, pg, drafted):
    missing_operation = drafted.model_copy(update={'calendar_operations': []})
    with pytest.raises(InvalidReview, match='Calendar scope requires exact operation review'):
        publisher.prepare_review(pg, archive, missing_operation)
    unrelated = drafted.model_copy(update={
        'subjects': [*drafted.subjects, ('christmas', 'saint:damasus-i', 'honored_member')],
    })
    with pytest.raises(InvalidReview, match='Subject relationship is absent'):
        publisher.prepare_review(pg, archive, unrelated)
    saturday = drafted.model_copy(update={
        'celebrations': {**drafted.celebrations,
                         'commune:bvm-on-saturday': ['bvm_saturday_directory_en']},
    })
    with pytest.raises(InvalidReview, match='Saturday memorial needs a reviewed occurrence'):
        publisher.prepare_review(pg, archive, saturday)


def test_changed_or_pending_review_cannot_seal_a_release(archive, pg, drafted):
    review = publisher.prepare_review(pg, archive, drafted)
    with pytest.raises(ValueError):
        publisher.SealApproval.model_validate(review)
    plan = publisher.ReviewPlan.model_validate(review['plan'])
    wrong_target = plan.model_copy(update={'target_id': 'f' * 64})
    with pytest.raises(InvalidReview, match='Approval differs'):
        publisher.seal_release(pg, archive, drafted, rehearsal_approval({'plan': wrong_target}))
    changed = drafted.model_copy(update={'biographies': {}})
    with pytest.raises(InvalidReview, match='Approval differs'):
        publisher.seal_release(pg, archive, changed, rehearsal_approval(review))
    with pg.connect() as connection:
        assert not publisher.publication_exists(connection)


def test_sealed_real_candidate_is_hidden_until_separate_activation(archive, pg, drafted, client):
    review = publisher.prepare_review(pg, archive, drafted)
    revision = review['plan']['revision_sha256']
    approval = rehearsal_approval(review)
    assert publisher.seal_release(pg, archive, drafted, approval) == 'sealed_inactive'
    assert publisher.seal_release(pg, archive, drafted, approval) == 'already_sealed'
    assert get(client, '/status').json()['active_release_id'] is None
    assert get(client, '/search').status_code == 503

    plan = publisher.prepare_activation(pg, None, revision)
    change = rehearsal_activation(plan)
    assert publisher.change_activation(pg, change) == 'activation_changed'
    assert publisher.change_activation(pg, change) == 'already_applied'
    assert get(client, '/status').json()['active_release_id'] == revision
    assert get(client, '/status', date='2026-12-00').status_code == 422
    assert get(client, '/status', date='2027-01-01').json() == {
        'state': 'unavailable_calendar_date', 'api_version': 'v1', 'active_release_id': None,
    }
    for lang, profile in [('en', 'us_ascension_sunday'), ('es', 'us_ascension_thursday')]:
        for date in ('2026-12-01', '2026-12-31'):
            status = get(client, '/status', date=date, lang=lang, profile=profile)
            assert status.json()['active_release_id'] == revision
            assert status.headers['cache-control'] == 'no-store'
        response = get(client, '/calendar/month/2026/12', lang=lang, profile=profile)
        assert response.status_code == 200
        assert len(response.json()['days']) == 31
        today = get(client, '/calendar/day/2026-12-11', lang=lang, profile=profile).json()
        assert today['occurrences'][1]['celebration_id'] == 'damasus-i'
        entry = get(client, '/celebrations/damasus-i', lang=lang).json()
        assert entry['overview'] == review['snapshot']['directory']['celebrations']['damasus-i']['text'][lang]['overview']
        assert entry['scripture'] == [] and entry['artwork'] == {'state': 'placeholder'}
    assert get(client, '/celebrations/angela-merici').status_code == 404
    assert get(client, '/calendar/month/2027/1').status_code == 404
    assert get(client, '/search').json()['total'] == 11
    for lang in ('en', 'es'):
        listed = []
        for category in ('saints', 'lord', 'marian', 'other'):
            rows = get(client, '/search', editorial=True, category=category, lang=lang).json()['items']
            listed.extend(item['id'] for item in rows)
        assert sorted(listed) == sorted(drafted.celebrations)
    holy_family = get(client, '/celebrations/holy-family').json()
    assert {link['id'] for link in holy_family['related_people']} == {'divine_person:jesus', 'saint:mary'}
    assert any(subject['id'] == 'saint:joseph' for subject in holy_family['subjects'])
    damasus = get(client, '/search', editorial=True, q='damaso', lang='en').json()
    assert damasus['total'] == 1
    assert (damasus['items'][0]['type'], damasus['items'][0]['id']) == ('celebration', 'damasus-i')
    marian = get(client, '/search', editorial=True, category='marian', lang='es').json()
    assert {item['id'] for item in marian['items']} == {'immaculate-conception', 'our-lady-of-guadalupe'}
    mary = get(client, '/identities/saint:mary').json()
    assert mary['biography'] is None
    assert {item['id'] for item in mary['celebrations']} == {
        'holy-family', 'immaculate-conception', 'our-lady-of-guadalupe',
    }
    assert get(client, '/search', editorial=True, q='Augustine').json()['items'] == []
    damasus = get(client, '/celebrations/damasus-i', profile='us_ascension_thursday').json()
    assert damasus['observances'] == [{'date': '2026-12-11', 'role': 'optional', 'rank': None}]
    with pytest.raises(IntegrityError), pg.begin() as connection:
        connection.execute(text('DELETE FROM saints_feasts_publication.review_receipt'))
    with pg.connect() as connection:
        assert connection.scalar(text('SELECT count(*) FROM saints_feasts_publication.activation_event')) == 1


def test_exchanging_and_rolling_back_requires_fresh_distinct_authorization(archive, pg, drafted):
    plan1 = publisher.prepare_review(pg, archive, drafted)
    pub1 = plan1['plan']['revision_sha256']
    publisher.seal_release(pg, archive, drafted, rehearsal_approval(plan1))
    alternative = drafted.model_copy(update={'biographies': {}})
    plan2 = publisher.prepare_review(pg, archive, alternative)
    pub2 = plan2['plan']['revision_sha256']
    publisher.seal_release(pg, archive, alternative, rehearsal_approval(plan2))
    first = rehearsal_activation(publisher.prepare_activation(pg, None, pub1))
    stale_alternate = rehearsal_activation(publisher.prepare_activation(pg, None, pub2))
    publisher.change_activation(pg, first)
    with pytest.raises(InvalidReview, match='Active pointer differs'):
        publisher.change_activation(pg, stale_alternate)
    switch = rehearsal_activation(publisher.prepare_activation(pg, pub1, pub2))
    publisher.change_activation(pg, switch)
    restore = rehearsal_activation(publisher.prepare_activation(pg, pub2, pub1))
    publisher.change_activation(pg, restore)
    with pytest.raises(InvalidReview, match='authorization is stale'):
        publisher.change_activation(pg, switch)
    remove = rehearsal_activation(publisher.prepare_activation(pg, pub1, None))
    publisher.change_activation(pg, remove)
    with pytest.raises(InvalidReview, match='authorization is stale'):
        publisher.change_activation(pg, first)
    with pg.connect() as connection:
        assert publisher.active_pointer(connection) is None
        assert connection.scalar(text('SELECT count(*) FROM saints_feasts_publication.release')) == 2
        assert connection.scalar(text('SELECT count(*) FROM saints_feasts_publication.activation_event')) == 4


def test_failed_activation_rolls_back_pointer_change(archive, pg, drafted, monkeypatch):
    review = publisher.prepare_review(pg, archive, drafted)
    revision = review['plan']['revision_sha256']
    publisher.seal_release(pg, archive, drafted, rehearsal_approval(review))
    authorization = rehearsal_activation(publisher.prepare_activation(pg, None, revision))

    def fail_ledger(_):
        raise RuntimeError('injected ledger error')

    with monkeypatch.context() as patch:
        patch.setattr(publisher, 'json_parameter', fail_ledger)
        with pytest.raises(RuntimeError, match='injected ledger error'):
            publisher.change_activation(pg, authorization)
    with pg.connect() as connection:
        assert publisher.active_pointer(connection) is None
        assert publisher.last_event(connection) is None
    assert publisher.change_activation(pg, authorization) == 'activation_changed'
