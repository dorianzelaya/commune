"""Read the final Saints & Feasts archive into validated draft rows."""
from collections import defaultdict
from datetime import date, timedelta
from hashlib import sha256
from io import BytesIO
import json
from zipfile import ZipFile

LANGUAGES = ('en', 'es')
TEXT_FIELDS = ('name', 'subtitle', 'overview', 'significance', 'reflection')
SATURDAY = 'commune:bvm-on-saturday'
MARY = 'saint:mary'
CALENDAR_ZIP = 'baseline/commune-calendar-research.zip'
BASE_EDITORIAL = 'baseline/commune-saints-feasts-spanish-05.json'
BASE_IDENTITY = 'baseline/commune-saints-feasts-identity-07.json'
PROVIDER_INDEX = 'baseline/commune-saints-master-01.json'
EDITORIAL_EDITS = 'current/commune-editorial-text-overlay-03.json'
SCRIPTURE_EDITS = 'current/commune-scripture-reference-overlay-01.json'
ARTWORK = 'baseline/commune-saints-feasts-artwork-08.json'
HELD_SCRIPTURE = {'boundary_adjustment_pending', 'resolver_fix_pending'}
EXPECTED_HOLDS = {
    ('angela-merici', 'resolver_fix_pending'),
    ('philip-and-james', 'boundary_adjustment_pending'),
    ('camillus-de-lellis', 'boundary_adjustment_pending'),
    ('damien-of-molokai', 'boundary_adjustment_pending'),
    ('korean-martyrs', 'boundary_adjustment_pending'),
}


class InvalidHandoff(ValueError):
    """An input does not match the reviewed handoff."""


def require(condition, reason):
    if not condition:
        raise InvalidHandoff(reason)


def digest(data):
    return sha256(data).hexdigest()


def keyed(records, key, label):
    result = {key(record): record for record in records}
    require(len(result) == len(records), f'Duplicate keys in {label}')
    return result


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def verify_archive(archive):
    names = archive.namelist()
    sums = json.loads(archive.read('SHA256SUMS.json'))
    require(len(names) == len(set(names)), 'Archive has duplicate member paths')
    require(set(names) == {*sums, 'SHA256SUMS.json'}, 'Archive manifest paths differ')
    for name, expected in sums.items():
        require(digest(archive.read(name)) == expected, f'Checksum mismatch for {name}')


def validate_baseline(drafts, identities, celebrations, baseline, baseline_ids, edits):
    old_text = keyed(baseline['entries'], lambda row: row['id'], 'baseline editorial')
    old_entities = keyed(baseline_ids['entities'], lambda row: row['id'], 'baseline identities')
    old_celebrations = keyed(baseline_ids['celebrations'], lambda row: row['id'],
                            'baseline celebrations')
    require(len(old_text) == 263 and old_text.keys() == old_celebrations.keys(),
            'Unexpected baseline celebration IDs')
    require(drafts.keys() == celebrations.keys() == old_text.keys() | {SATURDAY},
            'The Saturday memorial must be the sole added celebration')
    require(identities.keys() == old_entities.keys(), 'Permanent identity IDs differ from baseline')
    require(celebrations[SATURDAY]['entity_links'] == [
        {'celebration_id': SATURDAY, 'entity_id': MARY, 'role': 'primary_subject'}
    ], 'The Saturday memorial must honor the existing Mary identity')
    for key, original in old_entities.items():
        expected = original
        if key == MARY:
            expected = dict(original, source_entry_ids=[*original['source_entry_ids'], SATURDAY])
        require(identities[key] == expected, f'Unexpected identity change for {key}')
    for key, original in old_celebrations.items():
        require(celebrations[key] == original, f'Unexpected celebration link change for {key}')

    changes = keyed(edits['changes'], lambda row: (row['id'], row['language'], row['field']),
                    'editorial overlay')
    require(len(changes) == 13, 'Expected 13 reviewed prose changes')
    actual = set()
    for key, original in old_text.items():
        for lang in LANGUAGES:
            for field in TEXT_FIELDS:
                previous = original['localizations'][lang][field]
                current = drafts[key]['localizations'][lang][field]
                if previous != current:
                    edit_key = (key, lang, field)
                    edit = changes.get(edit_key)
                    require(edit and edit['expected_current'] == previous
                            and edit['replacement'] == current, f'Unexpected draft text at {edit_key}')
                    actual.add(edit_key)
    require(actual == changes.keys(), 'Draft is missing an editorial overlay change')


def add_editorial(rows, drafts, editorial, celebrations, index):
    provider_ids = {}
    for celebration_id, entry in drafts.items():
        links = celebrations[celebration_id]
        require(entry['kind'] == links['kind']
                and entry['calendar_source_ids'] == links['calendar_source_ids'],
                f'Editorial and identity records differ for {celebration_id}')
        rows['celebration'].append(dict(id=celebration_id, kind=entry['kind'], payload=entry))
        require(set(entry['localizations']) == set(LANGUAGES),
                f'Missing bilingual content for {celebration_id}')
        for lang in LANGUAGES:
            fields = {key: entry['localizations'][lang].get(key) for key in TEXT_FIELDS}
            require(all(map(nonempty, fields.values())), f'Empty {lang} text for {celebration_id}')
            rows['celebration_text'].append(dict(celebration_id=celebration_id, lang=lang, **fields))
        require(len(entry['sources']) == len(set(entry['sources'])),
                f'Duplicate editorial sources for {celebration_id}')
        for key in entry['sources']:
            require(key in editorial['sources'], f'Unknown editorial source {key}')
            rows['celebration_source'].append(
                dict(celebration_id=celebration_id, namespace='editorial', source_key=key))
        for key in entry['calendar_source_ids']:
            require(key not in provider_ids, f'Duplicate provider ID {key}')
            provider_ids[key] = celebration_id
            rows['provider_celebration'].append(
                dict(provider='liturcal', provider_id=key, celebration_id=celebration_id))
    require(provider_ids == index['provider_to_celebration_id'], 'Provider ID mapping differs')
    return provider_ids


def add_identities(rows, identities, celebrations, identity, editorial):
    for entity_id, entry in identities.items():
        biography_id = entry['biography_entry_id']
        require(entity_id.startswith(entry['kind'] + ':') and entity_id.split(':', 1)[1],
                f'Invalid typed identity {entity_id}')
        require(biography_id is None or (biography_id in celebrations
                and entry['status'] != 'identity_stub_only'), f'Invalid biography for {entity_id}')
        require(set(entry['source_entry_ids']) <= celebrations.keys(),
                f'Unknown source celebration for {entity_id}')
        rows['entity'].append(dict(id=entity_id, kind=entry['kind'], biography_id=biography_id,
                                   identity_status=entry['status'], payload=entry))
        require(set(entry['names']) == set(LANGUAGES)
                and all(map(nonempty, entry['names'].values())), f'Missing names for {entity_id}')
        for lang, name in entry['names'].items():
            rows['entity_name'].append(dict(entity_id=entity_id, lang=lang, name=name))
    for celebration_id, entry in celebrations.items():
        links = keyed(entry['entity_links'], lambda link: (link['entity_id'], link['role']),
                      f'identity links for {celebration_id}')
        for link in links.values():
            require(link['celebration_id'] == celebration_id and link['entity_id'] in identities,
                    f'Invalid identity link for {celebration_id}')
            rows['celebration_entity'].append(link)

    sources = editorial['sources'].keys() | identity['roster_review_sources'].keys()
    for group_id, group in identity['groups'].items():
        source_id = group['source_entry_id']
        require(group_id in identities and identities[group_id]['kind'] == 'saint_group'
                and source_id in celebrations, f'Invalid group {group_id}')
        require((set(group['source_keys']) | set(group.get('review_source_refs', []))) <= sources,
                f'Unknown roster source for {group_id}')
        rows['saint_group'].append(dict(entity_id=group_id, source_celebration_id=source_id,
                                        roster_status=group['roster_status'], payload=group))
        members = group['member_entity_ids']
        require(len(members) == len(set(members)), f'Duplicate group member in {group_id}')
        for ordinal, entity_id in enumerate(members, 1):
            require(entity_id in identities and group_id != entity_id,
                    f'Invalid member {entity_id} of {group_id}')
            rows['group_member'].append(dict(group_id=group_id, entity_id=entity_id, ordinal=ordinal))
    for field in ('alias_candidates', 'patronage_candidates', 'papacy_candidates'):
        for entry in identity[field]:
            require(entry['entity_id'] in identities
                    and (set(entry.get('source_keys', [])) | set(entry.get('review_source_refs', []))) <= sources
                    and ('source_entry_id' not in entry or entry['source_entry_id'] in celebrations)
                    and entry.get('pope_num') is None, f'Invalid {field} record for {entry["entity_id"]}')


def add_scripture(rows, drafts, scripture):
    queued = keyed(scripture['records'], lambda row: (row['entry_id'], row['scripture_index']),
                   'Scripture queue')
    expected = {(key, ordinal): ref for key, draft in drafts.items()
                for ordinal, ref in enumerate(draft['scripture'])}
    require(queued.keys() == expected.keys(), 'Scripture queue does not cover editorial drafts')
    held = set()
    for (celebration_id, ordinal), record in queued.items():
        status = record['semantic_review']['address_status']
        require(record['reference'] == expected[celebration_id, ordinal]
                and record['publication_approved'] is False
                and record['semantic_review']['publication_approved'] is False
                and record['runtime_status'] == 'not_verified',
                f'Scripture candidate no longer matches the draft at {celebration_id}:{ordinal}')
        if status in HELD_SCRIPTURE:
            held.add((celebration_id, status))
        else:
            require(status == 'candidate_retained_after_thematic_screen',
                    f'Unknown Scripture review status {status}')
        rows['scripture_candidate'].append(dict(
            celebration_id=celebration_id, ordinal=ordinal, review_status=status,
            publication_state='blocked' if status in HELD_SCRIPTURE else 'pending',
            original_reference=record['reference'], payload=record))
    require(held == EXPECTED_HOLDS, 'Scripture holds differ from the final review')


def add_calendar(rows, archive, calendar, provider_ids):
    days = {}
    with ZipFile(BytesIO(archive.read(CALENDAR_ZIP))) as provider:
        for year in calendar['coverage_years']:
            translated = {}
            for lang in LANGUAGES:
                data = json.loads(provider.read(f'liturcal-{lang}-{year}.json'))
                require(data['year'] == year and data['language'] == lang,
                        f'Wrong calendar source for {year}/{lang}')
                by_day = keyed(data['days'], lambda item: date.fromisoformat(item['date']),
                               f'calendar {year}/{lang}')
                start = date(year, 1, 1)
                expected = {start + timedelta(days=i) for i in range((date(year + 1, 1, 1) - start).days)}
                require(by_day.keys() == expected, f'Calendar dates are incomplete for {year}/{lang}')
                translated[lang] = by_day
            for day, en in translated['en'].items():
                es = translated['es'][day]
                require(day not in days, f'Duplicate calendar day {day}')
                days[day] = {'en': en, 'es': es}
                add_calendar_day(rows, day, en, es, provider_ids)
    for field in ('confirmed_date_operations', 'confirmed_restricted_commemorations'):
        for operation in calendar[field]:
            day = date.fromisoformat(operation['date'])
            require(day in days, f'Calendar operation has no source day {day}')
            for lang, raw in days[day].items():
                frozen = dict(primary_id=raw['id'], rank=raw['rank'], season=raw['season'],
                              colors=raw['colors'], optional_ids=[item['id'] for item in raw['optional']])
                require(all(frozen.get(key) == value
                            for key, value in operation['precondition'][lang].items()),
                        f'Calendar precondition differs on {day}/{lang}')
            rows['calendar_operation'].append(dict(
                day=day, profile=operation['profile'], action=operation['action'],
                target_id=operation['target_id'], review_state='proposed', payload=operation))


def add_calendar_day(rows, day, en, es, provider_ids):
    shared = ('id', 'rank', 'colors', 'season', 'seasonWeek', 'holyDay',
              'obligationLifted', 'transferredFrom')
    require(all(en[key] == es[key] for key in shared), f'Calendar structure differs on {day}')
    rows['calendar_day'].append(dict(day=day))
    rows['calendar_raw'].extend(dict(day=day, lang=lang, payload=item)
                                for lang, item in zip(LANGUAGES, (en, es)))
    for role in ('primary', 'optional', 'remembered'):
        english = [en] if role == 'primary' else en[role]
        spanish = [es] if role == 'primary' else es[role]
        require([item['id'] for item in english] == [item['id'] for item in spanish],
                f'{role} calendar occurrence IDs differ on {day}')
        for position, pair in enumerate(zip(english, spanish)):
            provider_id = pair[0]['id']
            location = dict(day=day, role=role, position=position)
            rows['occurrence'].append(dict(
                **location, provider='liturcal', provider_id=provider_id,
                celebration_id=provider_ids.get(provider_id), rank=pair[0].get('rank')))
            rows['occurrence_text'].extend(dict(**location, lang=lang, name=item['name'], payload=item)
                                           for lang, item in zip(LANGUAGES, pair))


def load_handoff(path, expected_digest):
    """Verify an explicitly identified archive and build its normalized draft rows."""
    archive_bytes = path.read_bytes()
    release_id = digest(archive_bytes)
    require(release_id == expected_digest, f'Archive SHA-256 differs: got {release_id}')
    rows = defaultdict(list)
    with ZipFile(BytesIO(archive_bytes)) as archive:
        verify_archive(archive)

        def read(name):
            return json.loads(archive.read(name))

        index = read('HANDOFF-INDEX.json')
        paths = index['current_paths']
        editorial, identity, calendar, scripture, issues, acceptance = (
            read(paths[key]) for key in ('editorial', 'identity', 'calendar', 'scripture',
                                         'issues', 'acceptance'))
        require(index['summary']['status'] == 'handoff_ready_draft_not_release_approved'
                and acceptance['passed'] == 0
                and all(item['status'] == 'pending' for item in acceptance['items']),
                'Only the pending final draft handoff is supported')
        drafts = keyed(editorial['entries'], lambda row: row['id'], 'editorial drafts')
        identities = keyed(identity['entities'], lambda row: row['id'], 'permanent identities')
        celebrations = keyed(identity['celebrations'], lambda row: row['id'], 'celebrations')
        validate_baseline(drafts, identities, celebrations, read(BASE_EDITORIAL),
                          read(BASE_IDENTITY), read(EDITORIAL_EDITS))
        provider_ids = add_editorial(rows, drafts, editorial, celebrations, read(PROVIDER_INDEX))
        add_identities(rows, identities, celebrations, identity, editorial)
        add_scripture(rows, drafts, scripture)
        add_calendar(rows, archive, calendar, provider_ids)

        for namespace, sources in (('editorial', editorial['sources']),
                                   ('identity', identity['roster_review_sources']),
                                   ('calendar', calendar['sources'])):
            rows['source'].extend(dict(namespace=namespace, source_key=key, payload=value)
                                 for key, value in sources.items())
        rows['open_issue'].extend(dict(id=item['id'], status=item['status'], payload=item)
                                 for item in issues)
        # Retain ancillary candidates, review evidence and the original baseline privately.
        for name in ('HANDOFF-INDEX.json', paths['acceptance'], paths['calendar'],
                     paths['identity'], BASE_EDITORIAL, BASE_IDENTITY, EDITORIAL_EDITS,
                     SCRIPTURE_EDITS, ARTWORK):
            rows['handoff_record'].append(dict(path=name, payload=read(name)))
        totals = {
            'celebrations': len(rows['celebration']),
            'localized_celebrations': len(rows['celebration_text']),
            'identities': len(rows['entity']),
            'celebration_links': len(rows['celebration_entity']),
            'group_memberships': len(rows['group_member']),
            'scripture_associations': len(rows['scripture_candidate']),
            'held_scripture_associations': sum(r['publication_state'] == 'blocked'
                                               for r in rows['scripture_candidate']),
            'calendar_dates': len(rows['calendar_day']),
            'localized_calendar_rows': len(rows['calendar_raw']),
            'calendar_operations': len(rows['calendar_operation']),
            'open_issues': len(rows['open_issue']),
            'archived_artwork_candidates': len(read(ARTWORK)['artworks']),
            'production_gates': len(acceptance['items']),
        }
        require(all(total == index['summary'][key] for key, total in totals.items()),
                f'Draft counts differ from the handoff: {totals}')
    return release_id, dict(rows)
