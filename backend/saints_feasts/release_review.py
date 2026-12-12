"""Build the exact public-shaped payload for a private editorial review."""
from datetime import date
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import Field, StringConstraints

from .calendar import PROFILES
from .publication import Directory, Label, Model, RecordId, public_calendar_day

Digest = Annotated[str, StringConstraints(pattern=r'^[0-9a-f]{64}$')]
Month = Annotated[str, StringConstraints(pattern=r'^\d{4}-(0[1-9]|1[0-2])$')]
SATURDAY = 'commune:bvm-on-saturday'


class InvalidReview(ValueError):
    """The proposed review crosses a content or calendar boundary."""


class CalendarDecision(Model):
    day: date
    action: Literal['add_optional_celebration', 'suppress_optional_celebration',
                    'classify_restricted_commemoration']
    target_id: RecordId


class Selection(Model):
    source_release: Digest
    months: list[Month] = Field(min_length=1)
    celebrations: dict[RecordId, list[Label]] = Field(min_length=1)
    identities: list[RecordId]
    subjects: list[tuple[RecordId, RecordId, str]]
    biographies: dict[RecordId, RecordId]
    calendar_operations: list[CalendarDecision]


def require(condition, message):
    if not condition:
        raise InvalidReview(message)


def unique_set(values, label):
    items = list(values)
    result = set(items)
    require(len(result) == len(items), f'Duplicate {label} in the selection')
    return result


def chosen_record(records, key, label):
    require(key in records, f'Selected {label} is absent from the draft: {key}')
    return records[key]


def source_url(value):
    if value is None:
        return None
    parsed = urlsplit(value)
    require(parsed.scheme in ('http', 'https') and parsed.hostname
            and not parsed.username and not parsed.password, 'Invalid editorial source URL')
    return value


def localized_rows(rows, id_field, fields):
    copy = {}
    for row in rows:
        item = {field: row[field] for field in fields} if len(fields) > 1 else row[fields[0]]
        copy.setdefault(row[id_field], {})[row['lang']] = item
    return copy


def review_directory(selection, rows):
    staged_celebrations = {row['id']: row for row in rows['celebration']}
    staged_entities = {row['id']: row for row in rows['entity']}
    text = localized_rows(rows['celebration_text'], 'celebration_id',
                          ('name', 'subtitle', 'overview', 'significance', 'reflection'))
    names = localized_rows(rows['entity_name'], 'entity_id', ('name',))
    sources = {row['source_key']: row['payload'] for row in rows['source']
               if row['namespace'] == 'editorial'}
    source_edges = {(row['celebration_id'], row['source_key'])
                    for row in rows['celebration_source'] if row['namespace'] == 'editorial'}
    staged_edges = {(row['celebration_id'], row['entity_id'], row['role'])
                    for row in rows['celebration_entity']}
    picked_entities = unique_set(selection.identities, 'identity')
    subjects = unique_set(selection.subjects, 'subject relationship')

    identities = {}
    for identity_id in sorted(picked_entities):
        row = chosen_record(staged_entities, identity_id, 'identity')
        identities[identity_id] = dict(kind=row['kind'], names=names[identity_id])

    celebrations = {}
    for celebration_id, source_keys in sorted(selection.celebrations.items()):
        row = chosen_record(staged_celebrations, celebration_id, 'celebration')
        wanted = unique_set(source_keys, 'source')
        require(wanted, f'Choose editorial sources for {celebration_id}')
        evidence = []
        for key in source_keys:
            require((celebration_id, key) in source_edges,
                    f'Editorial source {key} is not linked to {celebration_id}')
            source = sources[key]
            evidence.append(dict(title=source['title'], url=source_url(source.get('url'))))
        celebrations[celebration_id] = dict(kind=row['kind'], text=text[celebration_id],
                                             subjects=[], sources=evidence)

    for celebration_id, identity_id, role in sorted(subjects):
        require(celebration_id in celebrations and identity_id in identities
                and (celebration_id, identity_id, role) in staged_edges,
                f'Subject relationship is absent or outside the selection: {celebration_id}/{identity_id}')
        celebrations[celebration_id]['subjects'].append(dict(id=identity_id, role=role))

    for identity_id, celebration_id in selection.biographies.items():
        require(identity_id in identities and celebration_id in celebrations
                and staged_entities[identity_id]['biography_id'] == celebration_id,
                f'Biography is absent or outside the selection: {identity_id}/{celebration_id}')
        identities[identity_id]['biography_id'] = celebration_id

    # This workflow releases the reviewed bilingual copy, links and sources.
    # Optional material with separate evidence requirements has no input field.
    return Directory(identities=identities, celebrations=celebrations).model_dump(
        mode='json', exclude_defaults=True)


def review_calendar(selection, rows, projection):
    months = unique_set(selection.months, 'calendar month')
    available = {day['date'][:7] for day in projection}
    require(months <= available, 'Selected calendar month is outside the staged date range')
    celebrations = selection.celebrations
    staged = {(row['day'], row['action'], row['target_id']) for row in rows['calendar_operation']
              if row['day'].strftime('%Y-%m') in months
              and (row['target_id'] != SATURDAY or SATURDAY in celebrations)}
    wanted = unique_set(((row.day, row.action, row.target_id)
                         for row in selection.calendar_operations), 'calendar operation')
    missing = sorted(staged - wanted)
    extra = sorted(wanted - staged)
    require(staged == wanted,
            f'Calendar scope requires exact operation review. Missing: {missing}. Outside scope: {extra}')
    require(SATURDAY not in celebrations or any(target == SATURDAY for _, _, target in staged),
            'The Saturday memorial needs a reviewed occurrence in the selected calendar')

    calendar = []
    for day in projection:
        if day['date'][:7] not in months:
            continue
        # The approved national date may show unmatched provider observances
        # as text. The internal Saturday proposal needs its own editorial scope.
        public_day = dict(day, occurrences=[
            item for item in day['occurrences']
            if item['provider_id'] != SATURDAY or SATURDAY in celebrations
        ])
        payload = public_calendar_day(public_day, celebrations, {})
        calendar.append(dict(profile=day['profile'], day=day['date'], lang=day['lang'],
                             payload=payload.model_dump(mode='json', exclude={'date'})))
    return sorted(calendar, key=lambda row: (row['profile'], row['day'], row['lang']))


def make_snapshot(selection, rows, projection):
    return {
        'contract_version': 1,
        'selection': selection.model_dump(mode='json'),
        'profiles': list(PROFILES),
        'directory': review_directory(selection, rows),
        'calendar': review_calendar(selection, rows, projection),
    }
