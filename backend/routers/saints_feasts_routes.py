"""Saints & Feasts HTTP contract backed exclusively by an active approved snapshot."""
from calendar import monthrange
from datetime import date as Date
from hashlib import sha256
import json
import os
import re
from typing import Annotated, Literal
import unicodedata

from fastapi import APIRouter, Depends, Path, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from pydantic import BeforeValidator, Field, ValidationError, field_validator
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from database import get_db
from saints_feasts.calendar import Profile, SUNDAY
from saints_feasts import publication as published

PREFIX = '/api/v1/saints-feasts'
UNAVAILABLE = 'unavailable_unapproved_release'
HONORIFICS = {'saint', 'saints', 'st', 'sts', 'san', 'santa', 'santos', 'santas',
              'santo', 'blessed', 'beato', 'beata', 'beatos', 'beatas',
              'bienaventurado', 'bienaventurada', 'bienaventurados', 'bienaventuradas'}


class Fault(Exception):
    def __init__(self, status, code):
        self.status = status
        self.code = code


class ApprovedRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def guarded(request):
            headers = {'Cache-Control': 'no-store'}
            try:
                response = await handler(request)
                response.headers.update(headers)
                return response
            except RequestValidationError:
                return JSONResponse({'code': 'invalid_query'}, 422, headers=headers)
            except Fault as exc:
                return JSONResponse({'code': exc.code}, exc.status, headers=headers)
            except (DBAPIError, ValidationError):
                # Release storage may be absent during rollout. Keep approved
                # data errors and database diagnostics out of the response.
                if request.url.path.rstrip('/') == PREFIX + '/status':
                    return JSONResponse(published.Status(state=UNAVAILABLE).model_dump(),
                                        headers=headers)
                return JSONResponse({'code': UNAVAILABLE}, 503, headers=headers)

        return guarded


errors = {code: {'model': published.Error} for code in (404, 409, 422, 503)}
router = APIRouter(prefix=PREFIX, tags=['saints-feasts'], route_class=ApprovedRoute)


def read_active_release(db):
    if os.getenv('SAINTS_FEASTS_ENABLED') != '1' or db.get_bind().dialect.name != 'postgresql':
        return None
    return published.active_release(db)


def require_release(db):
    release = read_active_release(db)
    if not release:
        raise Fault(503, UNAVAILABLE)
    return release


def normalized(value):
    folded = unicodedata.normalize('NFKD', value.casefold())
    return ' '.join(re.findall(r'[^\W_]+', ''.join(
        letter for letter in folded if not unicodedata.combining(letter))))


def bare(text):
    while True:
        first, _, remaining = text.partition(' ')
        if first not in HONORIFICS or not remaining:
            return text
        text = remaining


def score_match(query, label):
    text = normalized(label)
    if query == text:
        return 100
    left, right = bare(query), bare(text)
    if left == right:
        return 98
    if right.startswith(left):
        return 80
    return 60 if all(any(word.startswith(term) for word in right.split())
                     for term in left.split()) else 0


def best_match(query, names, aliases, lang):
    terms = [(names.at(locale), locale, 0) for locale in ('en', 'es')]
    if aliases:
        terms.extend((alias, locale, -2) for locale in ('en', 'es') for alias in aliases.at(locale))
    matches = []
    for label, locale, adjustment in terms:
        score = score_match(query, label)
        if score:
            matches.append((score + adjustment + 4 * (locale == lang), label, locale))
    return max(matches, default=(0, None, None))


def date_value(value):
    if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        raise ValueError('Expected an ISO civil date')
    return Date.fromisoformat(value)


def page_token(release, query, record=None):
    fields = query.model_dump(mode='json', exclude={'offset', 'page_token'})
    if 'editorial' in fields and not fields['editorial'] and fields['category'] is None:
        del fields['editorial'], fields['category']
    if 'q' in fields:
        fields['q'] = normalized(fields['q'])
    if fields.get('patronage'):
        fields['patronage'] = normalized(fields['patronage'])
    return sha256(json.dumps([release, fields, record], sort_keys=True).encode()).hexdigest()


def check_page(release, query, record=None):
    token = page_token(release, query, record)
    if (query.page_token and query.page_token != token) or (query.offset and not query.page_token):
        raise Fault(409, 'restart_required')
    return token


def get_page(items, query, meta, token):
    next_offset = query.offset + query.limit
    more = next_offset < len(items)
    return dict(meta=meta, total=len(items), items=items[query.offset:next_offset],
                next_offset=next_offset if more else None, page_token=token if more else None)


class LanguageQuery(published.Model):
    lang: published.Lang = 'en'


class CalendarQuery(LanguageQuery):
    profile: Profile = SUNDAY


class StatusQuery(CalendarQuery):
    date: Annotated[Date, BeforeValidator(date_value)] | None = None


class MemberQuery(LanguageQuery):
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
    page_token: str | None = Field(default=None, pattern=r'^[a-f0-9]{64}$')


class SearchQuery(MemberQuery, CalendarQuery):
    q: str = Field(default='', max_length=120)
    scope: Literal['all', 'identity', 'celebration'] = 'all'
    kind: str | None = Field(default=None, pattern=r'^[a-z][a-z0-9_-]{0,79}$')
    date: Date | None = None
    rank: published.Rank | None = None
    role: published.Role | None = None
    patronage: str | None = Field(default=None, max_length=120)
    editorial: bool = False
    category: Literal['saints', 'lord', 'marian', 'other'] | None = None

    @field_validator('date', mode='before')
    @classmethod
    def civil_date(cls, value):
        return value if value is None or isinstance(value, Date) else date_value(value)


class CalendarDay(published.Day):
    meta: published.Meta
    profile: Profile


class CalendarMonth(published.Model):
    meta: published.Meta
    profile: Profile
    year: int
    month: int
    days: list[published.Day]


def identity_link(record_id, record, lang):
    return published.Link(type='identity', id=record_id, kind=record.kind, name=record.names.at(lang))


def celebration_link(record_id, record, lang):
    return published.Link(type='celebration', id=record_id, kind=record.kind,
                          name=record.text.at(lang).name)


def primary_biographies(celebration_id, record, directory, lang):
    """Link secondary celebrations to approved biographies, never inferred names."""
    if record.kind not in {'individual_saint', 'blessed', 'saint_group', 'saint_related_celebration'}:
        return []
    links = {}
    for subject in record.subjects:
        if subject.role != 'primary_subject':
            continue
        identity = directory.identities.get(subject.id)
        biography_id = identity.biography_id if identity else None
        if not biography_id or biography_id == celebration_id:
            continue
        biography = directory.celebrations.get(biography_id)
        if biography and biography.kind in {'individual_saint', 'blessed'} and any(
                entry.id == subject.id and entry.role == 'primary_subject' for entry in biography.subjects):
            links[biography_id] = celebration_link(biography_id, biography, lang)
    return list(links.values())


def related(link, role):
    return published.Related(**link.model_dump(), role=role)


def approved_day(day, directory):
    # Provider-only or unlinked dates still display localized text. Even in
    # the approved store, links must resolve inside the same release.
    occurrences = [
        item if item.celebration_id in directory.celebrations else item.model_copy(
            update={'celebration_id': None})
        for item in day.occurrences
    ]
    return day.model_copy(update={'occurrences': occurrences})


def calendar_matches(db, release, query):
    if not any(value is not None for value in (query.date, query.rank, query.role)):
        return None
    if query.scope != 'celebration':
        raise Fault(422, 'invalid_query')
    days = published.load_days(db, release, query.profile, query.lang, query.date, query.date)
    if query.date and not days:
        raise Fault(404, 'calendar_date_unavailable')
    return {item.celebration_id for day in days for item in day.occurrences
            if (not query.role or query.role == item.role)
            and (not query.rank or query.rank == (item.rank or 'unspecified'))}


def search_items(db, release, query, directory):
    term = normalized(query.q)
    patronage = normalized(query.patronage) if query.patronage is not None else None
    if ((query.q.strip() and not term)
            or (query.kind and query.scope == 'all')
            or (query.patronage is not None and (query.scope != 'identity' or not patronage))):
        raise Fault(422, 'invalid_query')

    occurrence_ids = calendar_matches(db, release, query)
    candidates = []
    if query.scope in ('all', 'identity'):
        for record_id, record in directory.identities.items():
            if (patronage and not any(score_match(patronage, value) for entry in record.patronages
                    if entry.source_celebration_id in directory.celebrations
                    for value in (entry.names.en, entry.names.es))):
                continue
            candidates.append((identity_link(record_id, record, query.lang),
                               record.names, record.aliases, record.biography_id in directory.celebrations))
    if query.scope in ('all', 'celebration'):
        for record_id, record in directory.celebrations.items():
            if occurrence_ids is not None and record_id not in occurrence_ids:
                continue
            names = published.Localized[published.Label](en=record.text.en.name, es=record.text.es.name)
            candidates.append((celebration_link(record_id, record, query.lang), names, None, False))

    results = []
    for link, names, aliases, biography in candidates:
        if query.kind and link.kind != query.kind:
            continue
        score, label, language = best_match(term, names, aliases, query.lang) if term else (0, None, None)
        if not term or score:
            item = published.SearchItem(**link.model_dump(), matched_text=label,
                                        matched_language=language, biography_available=biography)
            results.append((-score, normalized(link.name), link.type, link.id, item))
    results.sort(key=lambda item: item[:4])
    return [item[-1] for item in results]


def editorial_search(query, directory):
    """Search approved labels, titles and aliases, using one row per article."""
    term = normalized(query.q)
    if query.q.strip() and not term:
        return []
    saint_kinds = {'individual_saint', 'blessed', 'saint_group', 'saint_related_celebration'}
    by_kind = {kind: 'saints' for kind in saint_kinds} | {
        'christ_or_mystery': 'lord', 'marian_celebration': 'marian',
    }
    links = {key: celebration_link(key, record, query.lang)
             for key, record in directory.celebrations.items()}
    linked = {subject.id for record in directory.celebrations.values() for subject in record.subjects}
    linked.update(member for record in directory.identities.values() if record.roster_status
                  for member in record.members)
    results = {}
    eligible = {key for key, record in directory.celebrations.items()
                if not query.category or query.category == by_kind.get(record.kind, 'other')}

    def add(link, names, aliases=None):
        score, label, lang = best_match(term, names, aliases, query.lang) if term else (0, None, None)
        if term and not score:
            return
        key = (link.type, link.id)
        if key not in results or score > results[key][0]:
            article = directory.celebrations.get(link.id) if link.type == 'celebration' else None
            subtitle = article.text.at(query.lang).subtitle if article else None
            results[key] = (score, published.SearchItem(**link.model_dump(), matched_text=label,
                                                       matched_language=lang, subtitle=subtitle,
                                                       primary_biographies=primary_biographies(link.id, article, directory, query.lang) if article else []))

    for key, record in directory.celebrations.items():
        if key not in eligible:
            continue
        names = published.Localized(en=record.text.en.name, es=record.text.es.name)
        titles = published.Localized(en=[record.text.en.subtitle], es=[record.text.es.subtitle])
        add(links[key], names, titles)

    if term:
        for key, record in directory.identities.items():
            link = links.get(record.biography_id)
            if query.category:
                if link and link.id in eligible:
                    add(link, record.names, record.aliases)
            elif link or key in linked or (record.roster_status and record.members):
                add(link or identity_link(key, record, query.lang), record.names, record.aliases)

    return [item for _, item in sorted(results.values(), key=lambda pair: (
        -pair[0], bare(normalized(pair[1].name)), pair[1].id,
    ))]


@router.get('/status', response_model=published.Status, responses={422: errors[422]})
def status(query: Annotated[StatusQuery, Query()], db: Session = Depends(get_db)):
    release = read_active_release(db)
    if not release:
        return published.Status(state=UNAVAILABLE)
    if query.date is not None and not published.load_days(
            db, release, query.profile, query.lang, query.date, query.date):
        return published.Status(state='unavailable_calendar_date')
    return published.Status(state='available', active_release_id=release)


@router.get('/search', response_model=published.SearchResult, responses=errors)
def search(query: Annotated[SearchQuery, Query()], db: Session = Depends(get_db)):
    release = require_release(db)
    token = check_page(release, query)
    directory = published.load_directory(db, release)
    items = editorial_search(query, directory) if query.editorial or query.category else search_items(
        db, release, query, directory)
    meta = published.Meta(release_id=release, lang=query.lang)
    return published.SearchResult(**get_page(items, query, meta, token))


@router.get('/identities/{entity_id}', response_model=published.IdentityDetail, responses=errors)
def identity(entity_id: published.RecordId, query: Annotated[LanguageQuery, Query()],
             db: Session = Depends(get_db)):
    release = require_release(db)
    directory = published.load_directory(db, release)
    record = directory.identities.get(entity_id)
    if record is None:
        raise Fault(404, 'not_found')
    lang = query.lang
    biography = directory.celebrations.get(record.biography_id)
    relations = [
        related(celebration_link(key, celebration, lang), subject.role)
        for key, celebration in sorted(directory.celebrations.items())
        for subject in celebration.subjects if subject.id == entity_id
    ]
    groups = [identity_link(key, group, lang) for key, group in sorted(directory.identities.items())
              if entity_id in group.members]
    patrons = [published.Patronage(name=item.names.at(lang), source_celebration_id=item.source_celebration_id)
               for item in record.patronages if item.source_celebration_id in directory.celebrations]
    return published.IdentityDetail(
        **identity_link(entity_id, record, lang).model_dump(), meta=published.Meta(release_id=release, lang=lang),
        content_state='associated_celebration' if biography else 'identity_only',
        biography=celebration_link(record.biography_id, biography, lang) if biography else None,
        celebrations=relations, member_of=groups, patronages=patrons,
        group_member_count=sum(member in directory.identities for member in record.members)
        if record.roster_status else None,
        roster_status=record.roster_status, papacy_record_key=record.papacy_record_key)


@router.get('/identities/{entity_id}/members', response_model=published.MemberPage, responses=errors)
def members(entity_id: published.RecordId, query: Annotated[MemberQuery, Query()],
            db: Session = Depends(get_db)):
    release = require_release(db)
    token = check_page(release, query, entity_id)
    directory = published.load_directory(db, release)
    group = directory.identities.get(entity_id)
    if group is None or not group.roster_status:
        raise Fault(404, 'not_found')
    items = [identity_link(key, directory.identities[key], query.lang)
             for key in group.members if key in directory.identities]
    meta = published.Meta(release_id=release, lang=query.lang)
    return published.MemberPage(**get_page(items, query, meta, token),
                                group=identity_link(entity_id, group, query.lang),
                                roster_status=group.roster_status)


@router.get('/celebrations/{celebration_id}', response_model=published.CelebrationDetail, responses=errors)
def celebration(celebration_id: published.RecordId, query: Annotated[CalendarQuery, Query()],
                db: Session = Depends(get_db)):
    release = require_release(db)
    directory = published.load_directory(db, release)
    record = directory.celebrations.get(celebration_id)
    if record is None:
        raise Fault(404, 'not_found')
    lang = query.lang
    subjects = [related(identity_link(link.id, directory.identities[link.id], lang), link.role)
                for link in record.subjects if link.id in directory.identities]
    subject_ids = {subject.id for subject in subjects}
    related_celebrations = [celebration_link(key, entry, lang) for key, entry in directory.celebrations.items()
                            if key != celebration_id and any(s.id in subject_ids for s in entry.subjects)]
    profiles = [directory.identities[subject.id] for subject in subjects]
    other_subjects = {subject.id for link in related_celebrations
                      for subject in directory.celebrations[link.id].subjects}
    related_people = [subject for subject, profile in zip(subjects, profiles)
                      if subject.id in other_subjects or subject.id == 'divine_person:jesus'
                      or (profile.biography_id != celebration_id and profile.biography_id in directory.celebrations)
                      or any(subject.id in group.members for group in directory.identities.values())
                      or (profile.roster_status and any(key in directory.identities for key in profile.members))]
    patronages = {item.names.at(lang): published.Patronage(name=item.names.at(lang),
                  source_celebration_id=item.source_celebration_id)
                  for profile in profiles if profile.biography_id == celebration_id
                  for item in profile.patronages if item.source_celebration_id in directory.celebrations}
    return published.CelebrationDetail(
        **celebration_link(celebration_id, record, lang).model_dump(),
        **record.text.at(lang).model_dump(exclude={'name'}), meta=published.Meta(release_id=release, lang=lang),
        subjects=subjects, related_people=related_people,
        primary_biographies=primary_biographies(celebration_id, record, directory, lang),
        sources=record.sources, scripture=record.scripture.at(lang) if record.scripture else [],
        artwork=record.artwork.at(lang) if record.artwork else published.Placeholder(),
        life_dates=record.life_dates.at(lang) if record.life_dates else None, prayer_ids=record.prayer_ids,
        papacy_record_key=next((profile.papacy_record_key for profile in profiles
                               if profile.biography_id == celebration_id and profile.papacy_record_key), None),
        observances=published.load_observances(db, release, query.profile, lang, celebration_id),
        related_celebrations=related_celebrations, patronages=list(patronages.values()))


@router.get('/calendar/day/{day}', response_model=CalendarDay, responses=errors)
def calendar_day(day: Annotated[str, Path(pattern=r'^\d{4}-\d{2}-\d{2}$')],
                 query: Annotated[CalendarQuery, Query()], db: Session = Depends(get_db)):
    try:
        civil = date_value(day)
    except ValueError:
        raise Fault(422, 'invalid_query') from None
    release = require_release(db)
    days = published.load_days(db, release, query.profile, query.lang, civil, civil)
    if not days:
        raise Fault(404, 'calendar_date_unavailable')
    directory = published.load_directory(db, release)
    return CalendarDay(**approved_day(days[0], directory).model_dump(),
                       meta=published.Meta(release_id=release, lang=query.lang), profile=query.profile)


@router.get('/calendar/month/{year}/{month}', response_model=CalendarMonth, responses=errors)
def calendar_month(year: Annotated[int, Path(ge=1, le=9999)], month: Annotated[int, Path(ge=1, le=12)],
                   query: Annotated[CalendarQuery, Query()], db: Session = Depends(get_db)):
    release = require_release(db)
    _, length = monthrange(year, month)
    days = published.load_days(db, release, query.profile, query.lang,
                               Date(year, month, 1), Date(year, month, length))
    if len(days) != length:
        raise Fault(404, 'calendar_date_unavailable')
    directory = published.load_directory(db, release)
    return CalendarMonth(meta=published.Meta(release_id=release, lang=query.lang),
                         profile=query.profile, year=year, month=month,
                         days=[approved_day(day, directory) for day in days])
