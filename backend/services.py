import httpx
from datetime import date
from reference_parser import parse_reference, strip_markup
from book_mapper import get_slug
from psalm_converter import convert_psalm_reference

# The Douay-Rheims source rejects requests that do not look like a normal
# browser client. Without these headers the backend silently received
# non-200 responses and every reading came back with an empty body — the
# citation would render with no verse text under it. bible_routes.py sends
# the same headers for the same reason.
UPSTREAM_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
}


async def fetch_verse_text(book_slug: str, chapter: int, verse_ranges: list) -> str:
    """
    Fetches verse text from the Douay-Rheims API for a given book, chapter,
    and list of verse ranges. Returns a single clean string of the passage.
    """
    url = f"https://thedouayrheims.com/api/chapter/{book_slug}/{chapter}"

    try:
        async with httpx.AsyncClient(follow_redirects=True) as client:
            response = await client.get(url, headers=UPSTREAM_HEADERS, timeout=20)
    except Exception as e:
        # Log rather than swallow. A silent empty string here is what made
        # this failure mode look like "the readings just stopped working".
        print(f"[readings] request failed for {url}: {type(e).__name__}: {e}", flush=True)
        return ""

    if response.status_code != 200:
        print(
            f"[readings] upstream returned {response.status_code} for {url}",
            flush=True,
        )
        return ""

    data = response.json()
    # verse 0 is the 1610 chapter argument, an editorial summary rather than
    # scripture. Our own table is filtered for it and the upstream has to be
    # too, or a reading fetched over the network starts with a headnote.
    verses = {v["verse"]: v["text"] for v in data.get("verses", [])
              if v.get("verse", 0) > 0}

    collected = []
    for start, end in verse_ranges:
        for verse_num in range(start, end + 1):
            text = verses.get(verse_num, "")
            if text:
                collected.append(strip_markup(text))

    return " ".join(collected)


def _as_ranges(verses):
    """[1,2,3,7,8] -> [(1,3),(7,8)]. The callers all want ranges.

    The citation's own order is kept. It used to sort, which reads like a
    tidying step and is not one: a lectionary citation can name its verses
    out of order on purpose. "Psalm 102:16-18, 19-21, 29, 22-23" is read at
    Mass in that order, and sorting moved verse 29 to the end of the
    reading. Verses are deduplicated keeping the first mention, because a
    citation like "2-3Ab, 3cd-4" names verse 3 twice and the reading should
    say it once.
    """
    out, seen = [], set()
    for v in verses:
        if v in seen:
            continue
        seen.add(v)
        if out and v == out[-1][1] + 1:
            out[-1][1] = v
        else:
            out.append([v, v])
    return [(a, b) for a, b in out]


def scripture_is_verified(reference: str, source: str) -> bool:
    """Whether this citation's mapping is confirmed.

    This is about the mapping alone. It is not enough on its own to call a
    passage verified, because the words being served are stored text that
    may predate the mapping: use verified_scripture_flags for that.
    """
    try:
        from scripture.resolver import resolve
        return bool(resolve(reference, source).verified)
    except Exception:
        return False


def _normalise(s):
    return ' '.join((s or '').split())


def verified_scripture_flags(db, items):
    """Which of these passages are confirmed, text and all.

    `items` is [(key, reference, source, text_being_served)] and the result
    is {key: bool}. A passage counts as verified only when three things
    hold: the resolver confirmed the mapping, our own text carries every
    verse the citation asks for, and the words about to be shown are those
    verses. The third is the point. The text is stored, not fetched per
    request, so a corrected mapping does not correct what the reader sees
    until the rebuild migration has run over it; without this check the
    flag would promise a passage had been verified while the words under it
    were still the ones resolved the old way.

    One query for the whole set, so a topic page costs the same as before.
    """
    items = list(items)
    texts = verified_scripture_texts(
        db, [(key, reference, source) for key, reference, source, _ in items])
    return {key: key in texts and _normalise(texts[key]) == _normalise(served)
            for key, _, _, served in items}


def verified_scripture_texts(db, items):
    """Load complete English text for confirmed (key, reference, source) plans."""
    from scripture.resolver import resolve

    plans, wanted = {}, set()
    for key, reference, source in items:
        try:
            r = resolve(reference, source)
        except Exception:
            plans[key] = None
            continue
        if not r.verified or not r.segments:
            plans[key] = None
            continue
        verses = [(r.slug, ch, v) for ch, vs in r.segments for v in vs]
        plans[key] = verses
        wanted.update((slug, ch) for slug, ch, _ in verses)

    found = {}
    if wanted:
        from sqlalchemy import text as _sql
        clauses, params = [], {}
        for i, (slug, ch) in enumerate(sorted(wanted)):
            clauses.append(f'(book_slug = :s{i} and chapter_num = :c{i})')
            params[f's{i}'] = slug
            params[f'c{i}'] = ch
        rows = db.execute(_sql(
            'select book_slug, chapter_num, verse_num, text from bible_verses '
            'where verse_num > 0 and (' + ' or '.join(clauses) + ')'
        ), params).mappings().all()
        for row in rows:
            found[(row['book_slug'], row['chapter_num'], row['verse_num'])] = \
                (row['text'] or '').strip()

    out = {}
    for key, verses in plans.items():
        if not verses:
            continue
        parts = [found.get(v) for v in verses]
        if all(parts):
            out[key] = ' '.join(parts)
    return out


def matthew_5_selects(reference, verses) -> bool:
    """Check the primary citation for Matthew 5 addresses with stale cache risk."""
    from scripture.citation import parse

    if not reference:
        return False
    try:
        citation = parse(reference)
        slug = get_slug(citation.book)
    except ValueError:
        return False
    return slug == 'matthew' and any(
        start <= verse and (end is None or verse <= end)
        for segment in citation.segments if segment.chapter == 5
        for start, end in segment.verses
        for verse in verses
    )


def spanish_matthew_5_affected(reference) -> bool:
    # The changed region is 13–35 in both source conventions, with
    # different verse boundaries inside it.
    return matthew_5_selects(reference, range(13, 36))


def resolved_segments(reference: str, source: str):
    """(slug, segments) for a citation, from the verified resolver first.

    The resolver knows which numbering each source writes in and has a
    checked verse map; it is used only when it reports the result verified.
    When it cannot confirm a mapping it returns verified=False rather than a
    best guess, and rather than show nothing we fall back to the parser the
    app used before, which is what the reader sees today. So the resolver can
    only correct a citation, never break one, and an unconfirmed mapping
    never decides what gets displayed.

    Segments come back as [(chapter, [(start, end), ...]), ...], the shape
    every caller already expects.
    """
    resolved = None
    try:
        from scripture.resolver import resolve
        r = resolve(reference, source)
        if r.segments:
            resolved = r.slug, [(ch, _as_ranges(vs)) for ch, vs in r.segments]
        if r.verified and resolved:
            return resolved
        print(f"[scripture] {reference!r} ({source}) not verified, trying the "
              f"previous parser: {'; '.join(r.notes[:2]) or 'no detail'}", flush=True)
    except Exception as e:
        print(f"[scripture] resolver failed on {reference!r} ({source}): "
              f"{type(e).__name__}: {e}", flush=True)

    try:
        return reading_segments(reference)
    except Exception as e:
        if resolved is None:
            raise
        # The previous parser cannot read this citation either, and there is
        # a difference between showing a passage whose mapping is not fully
        # confirmed and showing a blank reading. Take the unconfirmed one and
        # say so: it is still reported unverified by the resolver, nothing
        # treats it as checked, and the alternative here is nothing at all.
        print(f"[scripture] previous parser also failed on {reference!r} "
              f"({type(e).__name__}: {e}); falling back to the unconfirmed "
              f"mapping rather than an empty reading", flush=True)
        return resolved


def reading_segments(reference: str):
    """Resolve a lectionary citation to (slug, [(chapter, verse_ranges), ...]).

    Pulled out of fetch_reading_text so the Spanish path resolves citations
    exactly the same way: same parser, same psalm conversion, same handling
    of semicolon chapter jumps and cross-chapter runs. Two copies of this
    would drift.
    """
    parsed = parse_reference(reference)
    book = parsed["book"]
    chapter = parsed["chapter"]
    verse_ranges = parsed["verse_ranges"]
    cross_chapter_end = parsed.get("cross_chapter_end")
    additional_segments = parsed.get("additional_segments", [])

    # Psalm citations arrive in NAB/Hebrew numbering and the text is stored
    # in Vulgate numbering. Only the main chapter needs it: psalms do not
    # use the semicolon chapter-jump form in practice.
    if book in ("Psalm", "Psalms"):
        conversion = convert_psalm_reference(chapter, verse_ranges[0][0])
        chapter = conversion["vulgate_number"]
        offset = conversion["verse_offset"]
        if offset != 0:
            verse_ranges = [(s + offset, e + offset) for s, e in verse_ranges]

    slug = get_slug(book)

    if cross_chapter_end:
        # Plain ranges first, then the last range's start verse to the end of
        # the chapter, then verse 1 of the next chapter to the end verse.
        # "Galatians 4:22-24, 26-27, 31-5:1" is 4:22-24 and 4:26-27 before
        # the run from 4:31 into chapter 5.
        end_chapter, end_verse = cross_chapter_end
        run_start = verse_ranges[-1][0]
        return slug, [
            (chapter, verse_ranges[:-1] + [(run_start, 999)]),
            (end_chapter, [(1, end_verse)]),
        ]

    segments = [(chapter, verse_ranges)]
    for segment in additional_segments:
        segments.append((segment["chapter"], segment["verse_ranges"]))
    return slug, segments


# The Spanish text is a different printed edition. Its chapter mappings
# and the evidence for them are in scripture/spanish.py. The previous
# heuristic compared
# the two chapters' highest verse numbers and, if Spanish was shorter, shifted
# every verse by the difference, with a hand-kept set of exceptions and a
# blanket rule for the Psalter. That inferred an alignment from two counts,
# which is exactly what equal or unequal lengths cannot tell you, and the
# Psalter rule is wrong for this edition: it is already in our numbering.


def spanish_edition_state(db):
    """(ok, why, trusted) for the Spanish dataset in this database.

    `trusted` is the set of surfaces whose cached Spanish Scripture may be
    served, as recorded by their replacement migrations.

    Read on every call, deliberately. The first version cached a positive
    answer for the life of the process, which meant a database re-imported
    with a different dataset went on being served by a worker that had
    already said yes -- the exact combination the marker exists to prevent,
    surviving in memory after the thing it described was replaced. One
    `select` against a one-row table is not worth that.
    """
    from sqlalchemy import text as _sql
    from scripture import spanish as _sp
    try:
        row = db.execute(_sql(
            'select dataset, checksum, seek_migrated, readings_migrated '
            'from bible_editions_es order by applied_at desc limit 1')
        ).mappings().first()
    except Exception as e:                       # no table yet, or no column
        try:
            db.rollback()
        except Exception:
            pass
        return False, _sp.MISMATCH_NOTE.format(
            found=f'unreadable ({type(e).__name__}), which usually means the '
                  'Spanish tables are not there yet',
            want=_sp.DATASET), frozenset()
    if row is None:
        return False, _sp.MISMATCH_NOTE.format(
            found='nothing at all', want=_sp.DATASET), frozenset()
    ok, why = _sp.edition_matches(row['dataset'], row['checksum'])
    if not ok:
        return False, why, frozenset()
    trusted = frozenset(
        s for s in _sp.SURFACES if row[f'{s}_migrated'])
    return True, '', trusted


def spanish_edition_ready(db) -> tuple[bool, str]:
    """(ok, why) -- may this resolver serve Spanish Scripture at all?"""
    ok, why, _trusted = spanish_edition_state(db)
    return ok, why


def spanish_cache_trusted(db, surface: str) -> bool:
    """Has this surface's replacement migration run against this dataset?

    Until it has, every cached Spanish value in that surface was written
    under some other dataset and resolver, so it is ignored and the passage
    is resolved live instead. Nothing is written back in the meantime
    either: the replacement migrations guard their writes on the text they
    were reviewed against, and an app quietly filling columns between the
    dry run and the apply would block the whole run.
    """
    ok, _why, trusted = spanish_edition_state(db)
    return ok and surface in trusted


def spanish_segments(slug: str, segments):
    """Shared Douay segments -> this edition's (chapter, verse) rows.

    Returns (rows, absent, notes). Order is the order asked for, a native row
    reached twice is returned once, and a shared verse this edition does not
    contain comes back in `absent` rather than being quietly skipped or
    replaced by its neighbour.
    """
    from scripture import spanish as _sp
    rows, absent, notes = [], [], []
    seen = set()
    for chapter, ranges in segments:
        wanted = [v for start, end in ranges for v in range(start, end + 1)]
        res = _sp.to_edition(slug, chapter, wanted)
        for pair in res.pairs:
            if pair in seen:
                continue
            seen.add(pair)
            rows.append(pair)
        absent.extend(res.absent)
        notes.extend(res.notes)
    return rows, absent, notes


def spanish_reading_text(db, reference: str, source: str = "daily_readings"):
    """The same citation read out of bible_verses_es.

    Returns (text, absent, missing, notes), and the three failure kinds are
    kept apart because they mean entirely different things:

        absent   this edition does not contain the verse. A fact about a
                 printed book, settled by reading it, and the reader is
                 told so.
        missing  the verse should be in bible_verses_es and is not. That is
                 our database being wrong, not the edition, and calling it
                 an edition omission would hide a broken import behind a
                 notice about a book printed in 1884.
        notes    the citation could not be resolved at all.

    An empty text with nothing in any of the three never happens: a caller
    can tell "nothing to serve and here is why" from "nothing asked for".
    """
    from sqlalchemy import text as _sql
    if not reference:
        return '', [], [], []
    ready, why = spanish_edition_ready(db)
    if not ready:
        # A resolver/dataset mismatch is our fault, not an edition omission,
        # so it comes back as a note. Nothing is cached and nothing is served.
        return '', [], [], [why]
    try:
        slug, segments = resolved_segments(reference, source)
    except (ValueError, NotImplementedError, KeyError, IndexError) as e:
        print(f"[readings] spanish resolve failed for {reference!r}: "
              f"{type(e).__name__}: {e}", flush=True)
        return '', [], [], [f'the citation could not be resolved: '
                            f'{type(e).__name__}: {e}']

    rows, absent, notes = spanish_segments(slug, segments)
    collected, missing = [], []
    for chapter, verse in rows:
        got = db.execute(_sql(
            "select text from bible_verses_es where book_slug=:s "
            "and chapter_num=:c and verse_num=:v"),
            {"s": slug, "c": chapter, "v": verse}).scalar()
        if got and got.strip():
            collected.append(got.strip())
        else:
            # The mapping says this native verse exists, so its absence from
            # the table is a gap in our data, not in the edition.
            missing.append((chapter, verse))
            notes.append(f'{slug} {chapter}:{verse} is mapped but not in '
                         'bible_verses_es: the Spanish import is incomplete')
    return " ".join(collected).strip(), absent, missing, notes


def spanish_scripture(db, reference: str, source: str = "daily_readings",
                      stored: str | None = None, surface: str | None = None):
    """What to show a Spanish reader for one citation, and whether to keep it.

    Returns (text, cacheable). The three response paths -- the Bible reader,
    Seek and the Daily Readings -- all used to end with "or the English",
    each in its own way, so a Spanish reader could be served an English
    sentence under a Spanish heading by three different routes. This is the
    one place that decides, so they cannot drift apart again:

        stored text        kept when the surface and mapping still match.
        resolved whole     the Spanish text. Cacheable.
        resolved in part   the Spanish text plus the edition notice.
                           Cacheable: being short is a fact about the book.
        not in the edition the notice alone. Cacheable, same reason.
        anything else      FAILED_ES, and never cacheable. Our data, our
                           resolver, or a dataset this resolver does not
                           map. The next request tries again.

    `stored` is passed when the caller has a cached Spanish column to
    prefer, with `surface` naming which cache it is ('seek' or 'readings').
    It is served only once that surface's replacement migration has run
    against this dataset and the reference has no revised verse boundaries.
    Before that it is text written by some other
    resolver against some other dataset, and preferring it to live
    resolution was a hole straight through the deployment safeguard: the
    first version returned it before the dataset was checked at all, so a
    populated column served the old mapping's verses no matter what the
    database said it held. An empty citation returns ("", False): nothing
    was asked for, so nothing is said.
    """
    from scripture import spanish as _sp
    # The gate first, always, and before the cache is even looked at.
    ok, _why, trusted = spanish_edition_state(db)
    if not ok:
        return _sp.FAILED_ES, False
    if (stored and stored.strip() and surface in trusted
            and not spanish_matthew_5_affected(reference)):
        return stored, False
    if not reference:
        return '', False
    text_es, absent, missing, notes = spanish_reading_text(db, reference, source)
    # What counts as a failure, carefully: `notes` is not it. It also
    # carries the editorial note for the chapters that are numbered
    # differently, so "psalms 15: they split our 15:10 into their 15:10 and
    # 15:11" would have been read as a broken resolution and the psalm
    # served as a load failure. A failure is our table being short of a
    # verse the mapping names, or nothing coming back with the edition not
    # being the reason.
    if missing or (not text_es and not absent):
        return _sp.FAILED_ES, False
    if text_es and absent:
        return f'{text_es} [{_sp.UNAVAILABLE_ES}]', True
    if absent and not text_es:
        return _sp.UNAVAILABLE_ES, True
    return text_es, True


async def fetch_reading_text(reference: str, source: str = "daily_readings") -> str:
    """
    Takes a raw USCCB reference string like "Matthew 6:24-34" and returns
    the full clean verse text from the Douay-Rheims API.

    `source` says which numbering the citation is written in, and it has to
    be passed: the Seek seeders call this with hand written citations in
    ordinary modern numbering, which is not what the lectionary uses. Read
    with the wrong one, every psalm with a superscription comes back a
    verse out.

    Some citations, mostly for major feasts, jump chapters mid-reference
    with a semicolon rather than a hyphen — e.g.
    "Revelation 11:19a; 12:1-6a, 10ab" reads chapter 11 verse 19, then
    separately chapter 12 verses 1-6 and 10. parse_reference returns those
    as "additional_segments"; each is fetched and appended in citation
    order so the final text reads the same way the lectionary lays it out.
    """
    if not reference:
        return ""

    try:
        slug, segments = resolved_segments(reference, source)
        parts = []
        for chapter, ranges in segments:
            part = await fetch_verse_text(slug, chapter, ranges)
            if part:
                parts.append(part)
        return " ".join(parts).strip()

    except (ValueError, NotImplementedError) as e:
        return f"[Reading unavailable: {str(e)}]"


# The liturgical calendar API returns season, rank and celebration name but
# no colour, so it is derived here. Rules follow the Roman Rite in priority
# order and were checked against every day of 2026.
_SEASON_COLOR = {
    "Advent": "violet",
    "Christmas": "white",
    "Lent": "violet",
    "Holy Week": "violet",
    "Eastertide": "white",
    "Ordinary Time": "green",
}

# Gaudete and Laetare, the only two rose days in the year.
_ROSE_NAMES = (
    "3rd sunday of advent", "third sunday of advent", "gaudete",
    "4th sunday of lent", "fourth sunday of lent", "laetare",
)

# Red days whose names carry no martyr, apostle or evangelist title, so the
# title check below would never catch them. The Passion of St John the
# Baptist is the easy one to miss: it reads as an ordinary memorial.
_RED_NAMES = (
    "palm sunday", "passion sunday", "good friday", "pentecost",
    "exaltation of the holy cross", "triumph of the cross",
    "passion of saint john the baptist", "beheading",
)

_WHITE_NAMES = (
    "holy thursday", "maundy thursday", "easter vigil", "easter sunday", "chrism",
)

_RED_TITLES = ("martyr", "apostle", "evangelist")


def liturgical_color(season: str | None, rank: str | None, name: str | None) -> str:
    """
    Colour for a given day: green, violet, white, red or rose.

    Season alone is not enough. Red is driven by the celebration rather than
    the season, which is why Pentecost sits inside Eastertide, Good Friday
    inside Holy Week, and every martyr's memorial inside Ordinary Time.
    """
    n = (name or "").lower()

    if any(k in n for k in _ROSE_NAMES):
        return "rose"
    if any(k in n for k in _RED_NAMES):
        return "red"
    if any(k in n for k in _WHITE_NAMES):
        return "white"
    if "all souls" in n:
        return "violet"

    # In Lent and Advent a memorial is kept within the seasonal Mass, so the
    # season's violet wins over the saint's own colour. Feasts and
    # solemnities still take theirs.
    if rank == "MEMORIAL" and season in ("Lent", "Advent", "Holy Week"):
        return _SEASON_COLOR.get(season, "green")

    if rank in ("MEMORIAL", "FEAST", "SOLEMNITY"):
        return "red" if any(t in n for t in _RED_TITLES) else "white"

    return _SEASON_COLOR.get(season, "green")


async def fetch_daily_content(target_date: date) -> dict:
    """
    Fetches today's readings and saint data, combines references
    with full verse text, and returns a clean structured dict.
    """
    year = target_date.year
    month_day = target_date.strftime("%m-%d")

    readings_url = f"https://cpbjr.github.io/catholic-readings-api/readings/{year}/{month_day}.json"
    calendar_url = f"https://cpbjr.github.io/catholic-readings-api/liturgical-calendar/{year}/{month_day}.json"

    async with httpx.AsyncClient(follow_redirects=True) as client:
        readings_response = await client.get(readings_url, headers=UPSTREAM_HEADERS, timeout=20)
        calendar_response = await client.get(calendar_url, headers=UPSTREAM_HEADERS, timeout=20)

    readings_data = readings_response.json() if readings_response.status_code == 200 else {}
    calendar_data = calendar_response.json() if calendar_response.status_code == 200 else {}

    readings = readings_data.get("readings", {})

    first_reading_ref = readings.get("firstReading")
    psalm_ref = readings.get("psalm")
    second_reading_ref = readings.get("secondReading")
    gospel_ref = readings.get("gospel")

    first_reading_text = await fetch_reading_text(first_reading_ref) if first_reading_ref else ""
    psalm_text = await fetch_reading_text(psalm_ref) if psalm_ref else ""
    second_reading_text = await fetch_reading_text(second_reading_ref) if second_reading_ref else ""
    gospel_text = await fetch_reading_text(gospel_ref) if gospel_ref else ""

    celebration = calendar_data.get("celebration", {})
    season = readings_data.get("season") or calendar_data.get("season")

    return {
        "date": target_date.strftime("%Y-%m-%d"),
        "liturgical_season": season,
        "liturgical_color": liturgical_color(
            season, celebration.get("type"), celebration.get("name")
        ),
        "first_reading_ref": first_reading_ref,
        "first_reading_text": first_reading_text,
        "psalm_ref": psalm_ref,
        "psalm_text": psalm_text,
        "second_reading_ref": second_reading_ref,
        "second_reading_text": second_reading_text,
        "gospel_ref": gospel_ref,
        "gospel_text": gospel_text,
        "saint_name": celebration.get("name"),
        "saint_type": celebration.get("type"),
        "saint_description": celebration.get("description"),
        "saint_quote": celebration.get("quote"),
    }
