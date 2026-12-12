"""Private calendar projection of the reviewed 2026–2028 provider snapshot."""
from collections import defaultdict
from copy import deepcopy
from datetime import date, timedelta
from typing import Literal

from sqlalchemy import text

Profile = Literal['us_ascension_sunday', 'us_ascension_thursday']
SUNDAY, THURSDAY = 'us_ascension_sunday', 'us_ascension_thursday'
PROFILES = (SUNDAY, THURSDAY)
LANGUAGES = ('en', 'es')
MANIFEST_PATH = 'current/commune-calendar-correction-manifest-06.json'


class InvalidCalendar(ValueError):
    """The calendar does not match its reviewed inputs."""


def require(condition, message):
    if not condition:
        raise InvalidCalendar(message)


def reading_key(release, profile, day, rite, selection, lang, edition='provider_references'):
    return (release, profile, day, rite, selection, lang, edition)


def by_date(records):
    return {record['date']: record for record in records}


def obligation(day, record):
    sunday = date.fromisoformat(day).weekday() == 6
    special = record['holyDay'] and not record['obligationLifted']
    return {
        'sunday': sunday,
        'special': special,
        'special_lifted': record['obligationLifted'],
        'general': sunday or special,
        'scope': 'national_assumption_local_exceptions_pending',
    }


def apply_operations(selected, operations, saturday):
    # Compare both source languages to the same unmodified input. Multiple
    # operations on a date may all have preconditions on its original options.
    for op in operations:
        require(op['profile'] == 'us_national_baseline', 'Unexpected calendar operation profile')
        for lang, raw in selected.items():
            actual = dict(primary_id=raw['id'], rank=raw['rank'], season=raw['season'],
                          colors=raw['colors'], optional_ids=[item['id'] for item in raw['optional']])
            require(all(actual.get(key) == value for key, value in op['precondition'][lang].items()),
                    f'Calendar precondition differs on {op["date"]}/{lang}')

    result = {}
    for lang, raw in selected.items():
        options = {item['id']: item for item in raw['optional']}
        restricted = []
        for op in operations:
            target, action = op['target_id'], op['action']
            if action == 'add_optional_celebration':
                require(target == saturday['id'] and target not in options,
                        f'Invalid optional addition on {op["date"]}')
                options[target] = {'id': target, 'name': saturday['titles'][lang], 'rank': 'memorial'}
            else:
                require(target in options and action in (
                    'suppress_optional_celebration', 'classify_restricted_commemoration'),
                    f'Invalid optional operation on {op["date"]}')
                option = options.pop(target)
                if action == 'classify_restricted_commemoration':
                    require(option['name'] == op['provider_localized_names'][lang],
                            f'Restricted commemoration name differs on {op["date"]}/{lang}')
                    restricted.append({'id': target, 'name': option['name'], 'rank': 'commemoration',
                                       'scope': op['scope'], 'category': op['category']})
        result[lang] = (list(options.values()), restricted)
    return result


def check_localized_shape(selected, day, profile):
    en, es = (selected[lang] for lang in LANGUAGES)
    shared = ('id', 'season', 'seasonWeek', 'rank', 'colors', 'holyDay', 'obligationLifted')
    require(all(en[key] == es[key] for key in shared),
            f'Calendar fields differ by language on {day}/{profile}')
    for role in ('optional', 'remembered'):
        ids = [item['id'] for item in en[role]]
        require(ids == [item['id'] for item in es[role]] and len(set(ids)) == len(ids),
                f'Invalid bilingual {role} IDs on {day}/{profile}')


def reading_choices(key, record, rites, all_souls, alternate, all_souls_example):
    release, profile, day, lang = key
    raw = deepcopy(record['readings'])
    if rites:
        choices = []
        for rite in rites['rites']:
            code = rite.get('lectionary')
            choices.append(dict(
                key=reading_key(release, profile, day, rite['kind'], rite['selection_key'], lang),
                rite=deepcopy(rite), label=rite['labels'][lang], lectionary=code,
                references=[reading for reading in raw if code and reading['lectionary'] == code],
                status=rite['reading_set_status']))
        return choices

    if all_souls:
        return [dict(
            key=reading_key(release, profile, day, 'mass', 'all-souls:allowed-groups', lang),
            status=all_souls['status'], allowed_groups=deepcopy(all_souls['allowed_lectionary_groups']),
            note=all_souls['provider_notes'][lang],
            example=deepcopy(all_souls_example) if all_souls_example['date'] == day else None)]

    choices = [dict(
        key=reading_key(release, profile, day, 'mass', f'provider:{i}:{reading["lectionary"]}', lang),
        references=[reading], status='provider_references_not_resolved')
        for i, reading in enumerate(raw, 1)]
    if alternate:
        held = alternate.get('public_enabled') is False
        choices.append(dict(
            key=reading_key(release, profile, day, 'mass', 'sixth-sunday:seventh-sunday-alternate', lang),
            status='held' if held else 'confirmed_optional',
            alternate=deepcopy(alternate)))
    return choices


def projected_day(release, profile, day, lang, record, options, restricted, provider, rules):
    roles = (('primary', [record]), ('optional', options),
             ('restricted', restricted), ('remembered', record['remembered']))
    occurrences = []
    for role, items in roles:
        for position, item in enumerate(items):
            provider_id = item['id']
            occurrences.append(dict(role=role, position=position, name=item['name'],
                                    rank=item.get('rank'), provider_id=provider_id,
                                    celebration_id=provider.get(provider_id),
                                    **({'category': item['category'], 'scope': item['scope']}
                                       if role == 'restricted' else {})))
    key = (release, profile, day, lang)
    rites, all_souls, alternate, example = rules
    return dict(release_id=release, profile=profile, date=day, lang=lang, season=record['season'],
                season_label=record['seasonLabel'], season_week=record['seasonWeek'],
                colors=list(record['colors']), obligation=obligation(day, record),
                occurrences=occurrences, reading_choices=reading_choices(
                    key, record, rites, all_souls, alternate, example), selected_reading_key=None)


def project_calendar(release, raw_days, provider, manifest, operations):
    """Return private projected dates for both profiles. Source records stay immutable."""
    ascension = manifest['ascension_profiles']
    variants = by_date(ascension['thursday']['dates'])
    rites = by_date(manifest['triduum_rite_model'])
    all_souls = by_date(manifest['all_souls_reading_choices'])
    alternates = by_date(ascension['sixth_sunday_reading_choices'])
    saturday = manifest['new_internal_celebration_proposal']
    provider = {**provider, saturday['id']: saturday['id']}
    ordered = sorted(operations, key=lambda record: (record['date'], record['action'], record['target_id']))
    reviewed = sorted([*manifest['confirmed_date_operations'],
                       *manifest['confirmed_restricted_commemorations']],
                      key=lambda record: (record['date'], record['action'], record['target_id']))
    require(ordered == reviewed, 'Staged calendar operations differ from the reviewed manifest')
    ops_by_day = defaultdict(list)
    for operation in operations:
        ops_by_day[operation['date']].append(operation)
    excluded = {record['date'] for record in manifest['excluded_saturday_candidates']}
    require(not excluded.intersection(ops_by_day), 'Excluded Saturday has a calendar operation')

    years = manifest['coverage_years']
    start, end = date(min(years), 1, 1), date(max(years) + 1, 1, 1)
    required_days = {(start + timedelta(days=offset)).isoformat() for offset in range((end - start).days)}
    require(raw_days.keys() == required_days, 'Incomplete staged calendar date range')
    require((ops_by_day.keys() | variants.keys() | rites.keys() | all_souls.keys()
             | alternates.keys()) <= required_days, 'Calendar manifest contains an unsupported date')
    result = []
    for day, bilingual in sorted(raw_days.items()):
        require(bilingual.keys() == set(LANGUAGES) and all(row['date'] == day for row in bilingual.values()),
                f'Invalid localized calendar on {day}')
        variant = variants.get(day)
        if day in rites:
            require(all(row['id'] == rites[day]['id'] and row['rank'] == rites[day]['provider_rank']
                        for row in bilingual.values()), f'Triduum source differs on {day}')
        if day in all_souls:
            require(all(row['id'] == all_souls[day]['id'] for row in bilingual.values()),
                    f'All Souls source differs on {day}')
        for profile in PROFILES:
            selected = bilingual
            if variant and profile == THURSDAY:
                selected = {}
                for lang, raw in bilingual.items():
                    alt = raw.get(variant['selector'])
                    require(raw['id'] == variant['base_id'] and alt and alt['date'] == day
                            and alt['id'] == variant['thursday_profile_id']
                            and [r['lectionary'] for r in alt['readings']] == variant['reading_sets'][lang],
                            f'Ascension source differs on {day}/{lang}')
                    selected[lang] = alt
            adjusted = apply_operations(selected, ops_by_day[day], saturday)
            check_localized_shape(selected, day, profile)
            alternate = alternates.get(day)
            if alternate and alternate['only_profile'] != profile:
                alternate = None
            if alternate:
                require(all(alternate['primary_lectionary'] in [r['lectionary'] for r in row['readings']]
                            for row in selected.values()), f'Alternate reading source differs on {day}')
            rules = (rites.get(day), all_souls.get(day), alternate, manifest['all_souls_reference_example'])
            for lang, record in selected.items():
                result.append(projected_day(
                    release, profile, day, lang, record, *adjusted[lang], provider, rules))

    validate_obligations(result, manifest['obligation_rule'])
    honolulu_obligation_dates(manifest)
    return result


def validate_obligations(days, rules):
    observed = defaultdict(lambda: (set(), set(), set()))
    for day in days:
        value = day['date']
        sunday, additional, lifted = observed[day['profile'], day['lang'], value[:4]]
        flags = day['obligation']
        if flags['sunday']:
            sunday.add(value)
        elif flags['special']:
            additional.add(value)
        if flags['special_lifted']:
            lifted.add(value)
    for (profile, lang, year), (sundays, additional, lifted) in observed.items():
        expected = rules['verified_totals'][profile][year]
        require(sundays == {value for value in rules['sunday_dates'] if value.startswith(year)}
                and len(sundays | additional) == expected['total_distinct_obligation_dates']
                and additional == set(expected['additional_dates'])
                and lifted == set(expected['abrogated_special_dates']),
                f'Obligation totals differ for {profile}/{year}/{lang}')


def honolulu_obligation_dates(manifest):
    """The reviewed, obligation-only exception. Never a general calendar profile."""
    rules = manifest['obligation_rule']
    honolulu = rules['honolulu_obligation_profile']
    year = str(honolulu['year'])
    dates = {value for value in rules['sunday_dates'] if value.startswith(year)}
    dates.update(honolulu['additional_dates'])
    require(len(dates) == honolulu['total_distinct_dates'], 'Honolulu obligation totals differ')
    return dates


def project_release(connection, release):
    """Project an explicit private draft on a caller-owned read transaction."""
    params = {'release': release}
    manifest = connection.scalar(text("""
        SELECT payload FROM saints_feasts.handoff_record
        WHERE release_id = :release AND path = :manifest
    """), dict(params, manifest=MANIFEST_PATH))
    require(manifest is not None, 'The draft release has no reviewed calendar manifest')
    operations = connection.execute(text("""
        SELECT payload FROM saints_feasts.calendar_operation WHERE release_id = :release
    """), params).scalars().all()
    provider = dict(connection.execute(text("""
        SELECT provider_id, celebration_id FROM saints_feasts.provider_celebration
        WHERE release_id = :release AND provider = 'liturcal'
    """), params).tuples().all())
    raw_days = defaultdict(dict)
    for day, lang, payload in connection.execute(text("""
        SELECT day, lang, payload FROM saints_feasts.calendar_raw WHERE release_id = :release
    """), params):
        raw_days[day.isoformat()][lang] = payload
    return project_calendar(release, raw_days, provider, manifest, operations)
