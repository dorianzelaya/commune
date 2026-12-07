from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, date as date_cls
import pytz
import os
import httpx
import re
from database import get_db
from services import (resolved_segments, verified_scripture_flags,
                      spanish_reading_text, spanish_scripture,
                      spanish_cache_trusted, fetch_daily_content)
from scripture import spanish as sp
from auth import get_current_user
from saint_titles import lookup_title
import models

router = APIRouter(prefix="/readings", tags=["readings"])

WIKI_HEADERS = {
    "User-Agent": "Commune Catholic App/1.0 (https://catholic-companion-production.up.railway.app; contact via github.com/dorianzelaya)",
    "Accept": "application/json",
}

WIKI_API = "https://en.wikipedia.org/w/api.php"


def wiki_api_for(lang: str) -> str:
    """Each Wikipedia language is its own wiki with its own API host."""
    return f"https://{lang}.wikipedia.org/w/api.php"


def get_us_eastern_date():
    eastern = pytz.timezone('America/New_York')
    return datetime.now(eastern).date()


def resolve_target_date(date_param: str | None) -> date_cls:
    """
    Decide which liturgical day to serve.

    The client sends its own LOCAL date as ?date=YYYY-MM-DD. This matters
    because the liturgical day should match the day the user is actually
    living, not a fixed US coast. Previously the server always used US
    Eastern, so a Pacific user rolled over to tomorrow's readings roughly
    three hours early every night, and — because the frontend cache keys on
    local date while the server keyed on Eastern — the two could disagree
    and serve mismatched days.

    If the param is missing or malformed, fall back to US Eastern exactly
    as before. That fallback is what keeps every older client, and any
    direct call to /readings/today with no date, working unchanged.

    A malformed date never raises: it degrades to the Eastern default. A
    bad query string should not turn today's readings into an error page.
    """
    if not date_param:
        return get_us_eastern_date()

    try:
        return datetime.strptime(date_param.strip(), "%Y-%m-%d").date()
    except (ValueError, AttributeError):
        return get_us_eastern_date()


def translate_to_spanish(text: str) -> str | None:
    """Translate one short English blurb to Spanish with Claude.

    Used only for the saint blurb and quote, which the liturgical calendar
    supplies as free English prose. There is no table to map them through,
    so the alternative was showing English in Spanish mode or showing
    nothing. Returns None on any failure, and the caller then shows nothing
    rather than English.
    """
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key or not (text or "").strip():
        return None
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=key)
        msg = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1000,
            messages=[{
                "role": "user",
                "content": (
                    "Translate this into natural Spanish as a Catholic devotional "
                    "app would word it. Use the Spanish forms of saints' names and "
                    "place names. Reply with the translation only, no preamble.\n\n"
                    + text
                ),
            }],
        )
        out = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
        return out.strip() or None
    except Exception as e:
        print(f"[readings] spanish translation failed: {type(e).__name__}: {e}", flush=True)
        return None


def reading_locations(db, row):
    """Where each of today's citations lives in the reader: slug and chapter.

    Resolved here rather than in the browser because a psalm citation
    arrives in Hebrew numbering while the text is stored in the Vulgate, so
    "Psalm 98" opens Vulgate 97. resolved_segments already handles that, and
    settles chapter jumps and cross-chapter runs with it. A citation that
    will not resolve is left out rather than guessed at.
    """
    # Whether each citation is confirmed, mapping and stored words both.
    # The text here is what was cached when the day was first fetched, so a
    # corrected mapping does not correct it until the rebuild migration has
    # run; the flag has to answer for the words, not just the numbers.
    verified = verified_scripture_flags(db, [
        (slot, getattr(row, ref_key, None), "daily_readings",
         getattr(row, text_key, None) or "")
        for slot, ref_key, text_key in (
            ("first", "first_reading_ref", "first_reading_text"),
            ("psalm", "psalm_ref", "psalm_text"),
            ("second", "second_reading_ref", "second_reading_text"),
            ("gospel", "gospel_ref", "gospel_text"),
        )
        if getattr(row, ref_key, None)
    ])

    out = []
    for slot, ref_key in (
        ("first", "first_reading_ref"),
        ("psalm", "psalm_ref"),
        ("second", "second_reading_ref"),
        ("gospel", "gospel_ref"),
    ):
        ref = getattr(row, ref_key, None)
        if not ref:
            continue
        try:
            slug, segments = resolved_segments(ref, "daily_readings")
        except Exception:
            continue
        if not segments:
            continue
        chapter, ranges = segments[0]
        # The verse the citation actually starts on, so the reader opens
        # there rather than at the top of the chapter.
        verse = ranges[0][0] if ranges and ranges[0] else None
        out.append({
            "slot": slot,
            "ref": ref,
            "book_slug": slug,
            "chapter": chapter,
            "verse": verse,
            # See the Seek route: false means served but not confirmed.
            "scripture_verified": verified.get(slot, False),
        })
    return out


def spanish_reading_fields(db: Session, row):
    """The four readings in Spanish, resolved once per date and cached.

    Spanish mode never serves English. Three outcomes, kept apart because
    they are three different facts:

        no citation for the slot   nothing is rendered. There is no reading
                                   scheduled, so there is nothing to say
                                   about one.
        not in this edition        the Spanish notice. True of an 1884
                                   printing, so it is cached like any other
                                   resolved text.
        could not be loaded        FAILED_ES. Our data or our resolver, not
                                   the edition, and never cached: the next
                                   request tries again, and an import or a
                                   fix makes it right without anyone having
                                   to clear a row.

    Returning the English text under a Spanish heading was the old
    behaviour. It reads as though the Spanish Bible contains that English
    sentence, and it hides a broken import behind something that looks
    deliberate.

    A slot whose verses are part missing from our table and part genuinely
    absent from the edition is a load failure, not a partial reading. The
    text that would be built from it is short for two unrelated reasons and
    only one of them is true of the book, so it is never cached as valid.
    """
    # Cached Spanish is served only once the replacement migration has run
    # against the dataset now in the database. Before that, every cached
    # value was written by another resolver against another dataset, so it
    # is resolved live instead and not written back -- writing between the
    # migration's dry run and its apply would block the run, which guards
    # on the text it was reviewed against.
    trusted = spanish_cache_trusted(db, 'readings')
    slots = (
        ("first_reading_ref", "first_reading_text", "first_reading_text_es"),
        ("psalm_ref", "psalm_text", "psalm_text_es"),
        ("second_reading_ref", "second_reading_text", "second_reading_text_es"),
        ("gospel_ref", "gospel_text", "gospel_text_es"),
    )
    changed = False
    out = []
    for ref_key, en_key, es_key in slots:
        ref = getattr(row, ref_key)
        have = getattr(row, es_key)
        if not ref:
            out.append('')            # nothing scheduled: render nothing
            continue
        if have and trusted:
            out.append(have)
            continue
        got, cacheable = spanish_scripture(db, ref, surface='readings')
        if not cacheable or not trusted:
            # Our side, including the mixed case: some rows missing from our
            # table and some verses genuinely absent from the edition. That
            # is not a partial reading and must not be cached as one.
            print(f"[readings] spanish not cached for {ref!r}", flush=True)
            out.append(got or sp.FAILED_ES)
            continue
        setattr(row, es_key, got)
        changed = True
        out.append(got)
    if changed:
        db.commit()
    return tuple(out)


def spanish_saint_fields(db: Session, row) -> tuple[str | None, str | None]:
    """The saint blurb and quote in Spanish, translating once and caching.

    Translated on the first Spanish request for a date and stored on the
    row, so each day costs one short call however many readers open it.
    """
    changed = False
    if row.saint_description and not row.saint_description_es:
        got = translate_to_spanish(row.saint_description)
        if got:
            row.saint_description_es = got
            changed = True
    if row.saint_quote and not row.saint_quote_es:
        got = translate_to_spanish(row.saint_quote)
        if got:
            row.saint_quote_es = got
            changed = True
    if changed:
        db.commit()
    return row.saint_description_es, row.saint_quote_es


@router.get("/today")
async def get_today_readings(
    date: str | None = None,
    lang: str = "en",
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    target = resolve_target_date(date)
    today_str = target.strftime("%Y-%m-%d")

    cached = db.query(models.DailyContent).filter(
        models.DailyContent.date == today_str
    ).first()

    if cached:
        # Spanish serves the translated pair, and serves nothing rather than
        # English when a translation could not be made.
        if lang.lower() == "es":
            desc, quote = spanish_saint_fields(db, cached)
            r1, psalm, r2, gospel = spanish_reading_fields(db, cached)
        else:
            desc, quote = cached.saint_description, cached.saint_quote
            r1, psalm, r2, gospel = (cached.first_reading_text, cached.psalm_text,
                                     cached.second_reading_text, cached.gospel_text)
        return {
            "date": cached.date,
            "liturgical_season": cached.liturgical_season,
            "liturgical_color": cached.liturgical_color,
            "first_reading_ref": cached.first_reading_ref,
            "first_reading_text": r1,
            "psalm_ref": cached.psalm_ref,
            "psalm_text": psalm,
            "second_reading_ref": cached.second_reading_ref,
            "second_reading_text": r2,
            "gospel_ref": cached.gospel_ref,
            "gospel_text": gospel,
            "saint_name": cached.saint_name,
            "saint_type": cached.saint_type,
            "saint_description": desc,
            "saint_quote": quote,
            "locations": reading_locations(db, cached),
        }

    try:
        content = await fetch_daily_content(target)
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Could not fetch readings: {str(e)}")

    # A failed reading must never be cached. This table is written once per
    # date and read back forever after, so a transient upstream failure or
    # an unparsed citation gets frozen into the row permanently - an error
    # from August was still being served in October.
    #
    # A reading counts as failed if it HAS a citation but no usable text:
    # either the "[Reading unavailable" marker from fetch_reading_text, or
    # an empty string, which is what fetch_verse_text returns on a non-200
    # or a network error. Absence of a citation is not a failure - weekdays
    # have no second reading - so the ref is what decides whether text was
    # expected at all.
    #
    # The cost of being wrong here is an uncached date that refetches on
    # every request, which is slow and shows up in the logs. The cost of
    # the old behaviour was a blank or broken reading served forever.
    READING_SLOTS = (
        ("first_reading_ref", "first_reading_text"),
        ("psalm_ref", "psalm_text"),
        ("second_reading_ref", "second_reading_text"),
        ("gospel_ref", "gospel_text"),
    )
    unresolved = []
    for ref_key, text_key in READING_SLOTS:
        if not (content.get(ref_key) or "").strip():
            continue
        text = (content.get(text_key) or "").strip()
        if not text:
            unresolved.append(f"{text_key} (empty)")
        elif text.startswith("[Reading unavailable"):
            unresolved.append(f"{text_key} (unparsed)")

    if unresolved:
        print(
            f"[readings] not caching {content['date']}, "
            f"unresolved: {', '.join(unresolved)}",
            flush=True,
        )
        return content

    db_content = models.DailyContent(
        date=content["date"],
        liturgical_season=content["liturgical_season"],
        liturgical_color=content["liturgical_color"],
        first_reading_ref=content["first_reading_ref"],
        first_reading_text=content["first_reading_text"],
        psalm_ref=content["psalm_ref"],
        psalm_text=content["psalm_text"],
        second_reading_ref=content["second_reading_ref"],
        second_reading_text=content["second_reading_text"],
        gospel_ref=content["gospel_ref"],
        gospel_text=content["gospel_text"],
        saint_name=content["saint_name"],
        saint_type=content["saint_type"],
        saint_description=content["saint_description"],
        saint_quote=content.get("saint_quote"),
    )

    db.add(db_content)
    db.commit()
    db.refresh(db_content)

    return content


def clean_saint_name(name: str) -> str:
    """'Saint Ignatius of Loyola, Priest' -> 'Ignatius of Loyola'"""
    n = re.sub(r'^(Saint|St\.?|Blessed|Bl\.?|Venerable)\s+', '', name.strip(), flags=re.IGNORECASE)
    n = re.sub(r',.*$', '', n)          # drop ", Priest" / ", Bishop and Martyr"
    n = re.sub(r'\s+', ' ', n)
    return n.strip()


def title_candidates(clean_name: str):
    """Direct article titles to try, in order of preference."""
    return [
        clean_name,                    # Ignatius of Loyola
        f"Saint {clean_name}",         # Saint Martha
        f"{clean_name} (saint)",       # Disambiguated saints
    ]


def score_title(title, clean_name, name_parts):
    t = title.lower()
    cn = clean_name.lower()

    bad_words = ['painting', 'church', 'cathedral', 'basilica', 'altarpiece',
                 '(film)', 'parish', 'school', 'university', 'hospital', 'island',
                 'conspiracy', 'order of', 'society of', 'history of']
    if any(b in t for b in bad_words):
        return -1

    if not name_parts or not all(part in t for part in name_parts):
        return -1

    score = 0
    if t == cn:
        score += 100
    if t.startswith(cn):
        score += 50
    if 'saint' in t or t.startswith('st '):
        score += 20
    score += max(0, 40 - len(title))
    if ' and ' in t:
        score -= 30
    return score


def extract_page(content_data):
    """Pull (extract, image) out of a Wikipedia content response, or (None, None)."""
    pages = content_data.get("query", {}).get("pages", {})
    if not pages:
        return None, None
    page = list(pages.values())[0]
    if "missing" in page:
        return None, None
    extract = page.get("extract")
    if not extract or "may refer to:" in extract:
        return None, None
    image = page.get("original", {}).get("source") if page.get("original") else None
    return extract.strip(), image


async def fetch_page(client, title, api: str = WIKI_API):
    params = {
        "action": "query",
        "titles": title,
        "prop": "extracts|pageimages",
        "exintro": "true",
        "explaintext": "true",
        "piprop": "original",
        "redirects": 1,
        "format": "json",
    }
    resp = await client.get(api, params=params, headers=WIKI_HEADERS, timeout=20)
    if resp.status_code != 200:
        return None, None
    return extract_page(resp.json())



async def translated_article(client, title: str, lang: str):
    """The same article on another language's Wikipedia, via langlinks.

    Wikipedia stores the cross-language mapping itself, so the Spanish
    title is asked for rather than guessed. That matters because the
    Spanish article is rarely a translation of the title: "Teresa of
    Avila" is "Teresa de Jesus" there, and no transformation of the
    English string would produce it.

    Returns (None, None, None) when there is no article in that language,
    which is common for lesser-known saints. The caller then keeps the
    English one: a bio the reader can struggle through beats an empty page.

    The resolved title comes back as well, because it IS the saint's name in
    that language. The liturgical calendar only ever gives an English name,
    so this is the one trustworthy Spanish form available: Wikipedia's own
    cross-language mapping rather than a transformation of the English.
    """
    params = {
        "action": "query",
        "titles": title,
        "prop": "langlinks",
        "lllang": lang,
        "redirects": 1,
        "format": "json",
    }
    resp = await client.get(WIKI_API, params=params, headers=WIKI_HEADERS, timeout=20)
    if resp.status_code != 200:
        return None, None

    pages = resp.json().get("query", {}).get("pages", {}) or {}
    for page in pages.values():
        for link in page.get("langlinks") or []:
            target = link.get("*")
            if link.get("lang") == lang and target:
                alt_text, alt_image = await fetch_page(client, target, api=wiki_api_for(lang))
                return alt_text, alt_image, target
    return None, None, None


@router.get("/saint-wiki")
async def get_saint_wiki(
    name: str,
    description: str = "",
    lang: str = "en",
    debug: bool = False,
    user: models.User = Depends(get_current_user),
):
    """Look up a saint on Wikipedia by direct article title first,
    falling back to search only if that fails."""

    trace = {}
    clean = clean_saint_name(name)
    trace["clean_name"] = clean
    name_parts = [w.lower() for w in clean.split() if len(w) > 3]
    trace["name_parts"] = name_parts

    # Explicit mapping wins over any guessing. These are the days where the
    # liturgical name simply is not the Wikipedia title, so they are stated
    # outright rather than inferred.
    explicit = lookup_title(name)
    trace["explicit_title"] = explicit

    def out(text, image, reason=None, spanish_title=None):
        res = {"text": text, "image": image}
        if spanish_title:
            res["title"] = spanish_title
        if debug:
            if reason:
                trace["result"] = reason
            res["debug"] = trace
        return res

    async def finish(client, title, text, image, reason):
        """Return the article, in the requested language where one exists.

        The title is resolved against ENGLISH Wikipedia in every case,
        because that is where the explicit map, the title guesses and the
        search scoring were all built and verified. Only once a specific
        article is settled does the language swap happen, so a Spanish
        reader gets the right saint first and their own language second.
        """
        if lang and lang != "en":
            alt_text, alt_image, alt_title = await translated_article(client, title, lang)
            if alt_text:
                trace["translated_from"] = title
                trace["translated_title"] = alt_title
                return out(alt_text, alt_image or image, f"{reason} -> {lang}",
                           spanish_title=alt_title)
            trace["no_translation"] = title
        return out(text, image, reason)

    async with httpx.AsyncClient(follow_redirects=True) as client:
        # 0. Explicit mapping, if this day has one
        if explicit:
            try:
                text, image = await fetch_page(client, explicit)
                if text:
                    return await finish(client, explicit, text, image, f"explicit: {explicit}")
            except Exception as e:
                trace["explicit_error"] = f"{type(e).__name__}: {e}"

        # 1. Direct title lookup — this is how Wikipedia URLs actually work
        trace["tried_titles"] = []
        for candidate in title_candidates(clean):
            trace["tried_titles"].append(candidate)
            try:
                text, image = await fetch_page(client, candidate)
            except Exception as e:
                trace[f"error_{candidate}"] = f"{type(e).__name__}: {e}"
                continue
            if text:
                return await finish(client, candidate, text, image, f"direct hit: {candidate}")

        # 2. Search fallback — name only, no description words
        search_params = {
            "action": "query",
            "list": "search",
            "srsearch": f'"{clean}"',
            "format": "json",
            "srlimit": 8,
        }
        try:
            search_resp = await client.get(WIKI_API, params=search_params, headers=WIKI_HEADERS, timeout=20)
        except Exception as e:
            return out(None, None, f"search threw: {type(e).__name__}: {e}")

        if search_resp.status_code != 200:
            return out(None, None, f"search status {search_resp.status_code}")

        results = search_resp.json().get("query", {}).get("search", [])
        trace["result_titles"] = [r["title"] for r in results]

        best, best_score = None, 0
        scores = {}
        for r in results:
            s = score_title(r["title"], clean, name_parts)
            scores[r["title"]] = s
            if s > best_score:
                best_score, best = s, r
        trace["scores"] = scores

        # No fallback to an unscored result — wrong info is worse than none
        if not best:
            return out(None, None, "no acceptable search match")

        trace["chosen_title"] = best["title"]
        try:
            text, image = await fetch_page(client, best["title"])
        except Exception as e:
            return out(None, None, f"content threw: {type(e).__name__}: {e}")

        if not text:
            return out(None, None, "chosen page had no extract")

        return await finish(client, best["title"], text, image, f"search hit: {best['title']}")