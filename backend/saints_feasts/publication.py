"""Read only materialized, approved snapshots. Draft tables are not an API source."""
from datetime import date
from typing import Annotated, Generic, Literal, TypeVar
from urllib.parse import unquote, urlsplit

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator
from sqlalchemy import text

Lang = Literal['en', 'es']
Role = Literal['primary', 'optional', 'remembered', 'restricted']
Rank = Literal['solemnity', 'feast', 'memorial', 'commemoration', 'sunday', 'weekday', 'unspecified']
RecordId = Annotated[str, StringConstraints(
    pattern=r'^[a-z][a-z0-9_-]*(?::[a-z][a-z0-9_-]*)?$', min_length=1, max_length=120)]
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
T = TypeVar('T')


class Model(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Localized(Model, Generic[T]):
    en: T
    es: T

    def at(self, lang: Lang) -> T:
        return self.en if lang == 'en' else self.es


class Status(Model):
    state: Literal['unavailable_unapproved_release', 'unavailable_calendar_date', 'available']
    api_version: Literal['v1'] = 'v1'
    active_release_id: str | None = None


class Error(Model):
    code: str


class Meta(Model):
    release_id: str
    lang: Lang
    visibility: Literal['approved'] = 'approved'


class Link(Model):
    type: Literal['identity', 'celebration']
    id: RecordId
    name: Label
    kind: str


class Related(Link):
    role: str


class Subject(Model):
    id: RecordId
    role: str


class Page(Model):
    meta: Meta
    total: int
    next_offset: int | None
    page_token: str | None = None


class SearchItem(Link):
    subtitle: str | None = None
    primary_biographies: list[Link] = Field(default_factory=list)
    matched_text: str | None = None
    matched_language: Lang | None = None
    provisional_match: Literal[False] = False
    biography_available: bool = False


class SearchResult(Page):
    items: list[SearchItem]


class Artwork(Model):
    state: Literal['approved_asset'] = 'approved_asset'
    url: str
    caption: Label
    credit: Label
    license_url: str
    source_url: str

    @field_validator('url')
    @classmethod
    def local_asset(cls, value):
        path = urlsplit(unquote(value))
        if (not value.startswith('/') or value.startswith('//') or path.netloc or path.scheme
                or path.query or path.fragment or '\\' in path.path
                or '..' in path.path.split('/')):
            raise ValueError('Artwork must point to a local asset')
        return value


class Placeholder(Model):
    state: Literal['placeholder'] = 'placeholder'


class ScriptureLink(Model):
    reference: Label
    book: RecordId
    shared_addresses: list[tuple[int, int]] = Field(min_length=1)
    purpose: Literal['devotional'] = 'devotional'

    @field_validator('shared_addresses')
    @classmethod
    def positive_addresses(cls, value):
        if any(chapter < 1 or verse < 1 for chapter, verse in value):
            raise ValueError('Scripture chapter and verse must be positive')
        return value


class Source(Model):
    title: Label
    url: str | None = None


class ProfileObservance(Model):
    date: date
    rank: Rank | None = None
    role: Role


class Patronage(Model):
    name: Label
    source_celebration_id: RecordId


class PatronageRecord(Model):
    names: Localized[Label]
    source_celebration_id: RecordId


class CelebrationCopy(Model):
    name: Label
    subtitle: Label
    overview: Label
    significance: Label
    reflection: Label
    introduction: Label | None = None


class LifeDates(Model):
    # Reviewed display values can express estimates and year-only dates.
    birth: Label | None = None
    death: Label | None = None


class Celebration(Model):
    kind: Label
    text: Localized[CelebrationCopy]
    subjects: list[Subject] = Field(default_factory=list)
    sources: list[Source] = Field(default_factory=list)
    scripture: Localized[list[ScriptureLink]] | None = None
    artwork: Localized[Artwork] | None = None
    life_dates: Localized[LifeDates] | None = None
    prayer_ids: list[RecordId] = Field(default_factory=list)


class Identity(Model):
    kind: Label
    names: Localized[Label]
    aliases: Localized[list[Label]] | None = None
    biography_id: RecordId | None = None
    patronages: list[PatronageRecord] = Field(default_factory=list)
    papacy_record_key: str | None = None
    roster_status: str | None = None
    members: list[RecordId] = Field(default_factory=list)


class Directory(Model):
    identities: dict[RecordId, Identity]
    celebrations: dict[RecordId, Celebration]


class IdentityDetail(Link):
    meta: Meta
    content_state: Literal['associated_celebration', 'identity_only']
    biography: Link | None = None
    celebrations: list[Related]
    member_of: list[Link]
    group_member_count: int | None = None
    roster_status: str | None = None
    patronages: list[Patronage]
    papacy_record_key: str | None = None


class MemberPage(Page):
    group: Link
    roster_status: str
    items: list[Link]


class CelebrationDetail(Link):
    meta: Meta
    subtitle: str
    overview: str
    significance: str
    reflection: str
    introduction: Label | None = None
    life_dates: LifeDates | None = None
    prayer_ids: list[RecordId] = Field(default_factory=list)
    papacy_record_key: str | None = None
    subjects: list[Related]
    related_people: list[Related] = Field(default_factory=list)
    primary_biographies: list[Link] = Field(default_factory=list)
    sources: list[Source]
    artwork: Artwork | Placeholder
    scripture: list[ScriptureLink]
    observances: list[ProfileObservance] = Field(default_factory=list)
    related_celebrations: list[Link] = Field(default_factory=list)
    patronages: list[Patronage] = Field(default_factory=list)


class Occurrence(Model):
    role: Role
    position: int = Field(ge=0)
    name: Label
    rank: Rank | None = None
    celebration_id: RecordId | None = None
    category: str | None = None


class ReadingOption(Model):
    rite: Label
    selection: Label
    label: Label
    lectionary: str | None = None


class Day(Model):
    date: date
    season: str
    season_label: str
    season_week: int | None = None
    colors: list[str]
    obligation: Literal['unverified', 'obligatory', 'not_obligatory', 'dispensed'] = 'unverified'
    obligation_scope: Literal['national_assumption_local_exceptions_pending'] = (
        'national_assumption_local_exceptions_pending')
    occurrences: list[Occurrence]
    reading_options: list[ReadingOption] = Field(default_factory=list)


def public_calendar_day(projection, approved_celebrations, approved_reading_options):
    """Shape an explicitly reviewed calendar date for a publication snapshot.

    Reading options are supplied as reviewed labels keyed by their exact
    localized source address. The published result contains no reference
    payloads or private review evidence.
    """
    private_choices = {choice['key']: choice for choice in projection['reading_choices']}
    reading_options = []
    for key, label in approved_reading_options.items():
        choice = private_choices.get(key)
        if choice is None or choice['status'] == 'held':
            raise ValueError('Calendar reading option is absent or held')
        reading_options.append(ReadingOption(rite=key[3], selection=key[4], label=label,
                                            lectionary=choice.get('lectionary')))
    occurrences = [
        Occurrence(role=item['role'], position=item['position'], name=item['name'],
                   rank=item['rank'], category=item.get('category'),
                   celebration_id=item['celebration_id']
                   if item['celebration_id'] in approved_celebrations else None)
        for item in projection['occurrences']
    ]
    flags = projection['obligation']
    obligation = ('obligatory' if flags['general'] else 'dispensed'
                  if flags['special_lifted'] else 'not_obligatory')
    fields = {key: projection[key] for key in ('date', 'season', 'season_label', 'season_week', 'colors')}
    return Day(**fields, occurrences=occurrences, obligation=obligation,
               reading_options=reading_options)


def active_release(db):
    return db.scalar(text("""
        SELECT pointer.release_id
        FROM saints_feasts_publication.active_release AS pointer
        JOIN saints_feasts_publication.release AS release ON release.id = pointer.release_id
        WHERE pointer.singleton AND release.approved
    """))


def load_directory(db, release):
    payload = db.scalar(text("""
        SELECT directory FROM saints_feasts_publication.release WHERE id = :release AND approved
    """), {'release': release})
    return Directory.model_validate(payload)


def load_observances(db, release, profile, lang, celebration_id):
    rows = db.execute(text("""
        SELECT day, occurrence ->> 'rank' AS rank, occurrence ->> 'role' AS role
        FROM saints_feasts_publication.calendar_day
        CROSS JOIN LATERAL jsonb_array_elements(payload -> 'occurrences') AS occurrence
        WHERE release_id = :release AND profile = :profile AND lang = :lang
          AND occurrence ->> 'celebration_id' = :celebration_id
        ORDER BY day, (occurrence ->> 'position')::integer
    """), dict(release=release, profile=profile, lang=lang, celebration_id=celebration_id))
    return [ProfileObservance(date=day, rank=rank, role=role) for day, rank, role in rows]


def load_days(db, release, profile, lang, start=None, end=None):
    filters = ''
    params = dict(release=release, profile=profile, lang=lang)
    if start is not None:
        filters = 'AND day BETWEEN :start AND :end'
        params.update(start=start, end=end)
    rows = db.execute(text(f"""
        SELECT day, payload FROM saints_feasts_publication.calendar_day AS calendar
        JOIN saints_feasts_publication.release AS release ON release.id = calendar.release_id
        WHERE calendar.release_id = :release AND release.approved
          AND profile = :profile AND lang = :lang {filters}
        ORDER BY day
    """), params)
    return [Day.model_validate(dict(payload, date=day)) for day, payload in rows]
