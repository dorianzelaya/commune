"""The Spanish edition's own verse numbering, and how it meets ours.

Commune addresses Scripture by one shared set of numbers: the 1582/1610
Douay's, which is what `bible_verses` holds, what a saved verse stores and
what the reader navigates. The Spanish text is a different printed edition
and numbers some of its chapters differently, so it is stored at its own
numbering and translated here. Nothing is renumbered on the way in, because
the edition's numbers are part of the edition.

    shared address      Douay numbering. Saved verses, navigation, Seek.
    edition-native      Torres Amat 1883-1884 numbering, as stored.
    lectionary citation A modern citation, handled before this layer by
                        scripture/mapping.py, which converts it to a shared
                        address. This module never sees one.

Chapter mappings are established by reading the Spanish against the English
verse by verse. Equal chapter lengths can hide different verse boundaries,
as Matthew 5 shows. Unlisted chapters use identity numbering.

The English edition layer is not reused and must not be. In particular the
English psalm conversion, which turns a modern psalm number into ours, has
no business here: this edition is already in our Psalter numbering and
applying it would move every psalm from 10 onwards.

Three shapes of difference:

    merge     two of our verses are one of theirs. Both shared verses
              resolve to the same native row, and a range covering both
              must serve that row once.
    split     one of our verses is two of theirs. The shared verse resolves
              to both native rows, joined in native order.
    absent    our verse is not in this edition. There is nothing to serve
              and nothing may be substituted.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# --------------------------------------------------------------------------
# Provenance. Recorded here because this is the file that decides what the
# Spanish text is, so it is the file that should say where it came from.
# --------------------------------------------------------------------------
EDITION = {
    'translator': 'Félix Torres Amat',
    'edition': 'Nueva edición ilustrada por Gustavo Doré, reimpresión de la '
               '2.ª edición (Madrid 1832-1835)',
    'publisher': 'Montaner y Simón, Barcelona',
    'years': '1883-1884',
    'volumes': 4,
    'transcription': 'Emendatio, https://emendatio.reverdin.eu/bibles/'
                     'es-torres-amat-1884/',
    'transcription_licence': 'CC0-1.0',
    'text_licence': 'Public domain',
    'module': 'SpaTorresAmat1884, CrossWire SWORD, version 1.0 '
              '(2026-11-23), Versification=Vulg',
    'scans': 'Internet Archive, Universidad de Sevilla: AI156, AI157, '
             'AI158, AI159',
    'disclosed_accuracy': '0.54 residual faults per 1,000 words '
                          '(19 faults in a 35,320-word sample)',
}

# The notice shown when a passage is not in this edition. Spanish, because
# the reader asking for it is reading Spanish.
UNAVAILABLE_ES = 'Este pasaje no está incluido en esta edición de la Biblia.'
UNAVAILABLE_EN = 'This passage is not included in this edition of the Bible.'

# Different thing, different sentence. The notice above is a fact about an
# 1884 printing and is true forever. This one means our own data or resolver
# did not produce the passage, which is a fault on our side and may be fixed
# in an hour. Showing the first where the second is true tells the reader a
# printed book omits a verse it does not omit, so they are never merged and
# this one is never cached.
FAILED_ES = 'No se pudo cargar este pasaje.'
FAILED_EN = 'This passage could not be loaded.'

ABSENT = 'absent'

# --------------------------------------------------------------------------
# Which dataset this mapping belongs to.
#
# The mapping below describes SpaTorresAmat1884 and nothing else. The set it
# replaces numbered the Psalter differently and was handled by an offset
# guessed at request time from the highest verse number in the chapter, which
# this file deliberately removed. So deploying this resolver over the old
# rows does not simply lose the chapter corrections: every psalm the old
# heuristic used to shift is served at the wrong verse, silently, because
# both datasets are the same shape and nothing in the rows says which one
# they are.
#
# `bible_editions_es` carries one row naming the dataset in the table. The
# resolver serves Spanish Scripture only when it finds its own name there.
# Anything else -- the old set, a half-finished import, no table at all --
# is a mismatch, and a mismatch serves no Spanish Scripture rather than
# plausible-looking wrong verses. English is a separate table and a separate
# path and is unaffected either way.
# --------------------------------------------------------------------------
DATASET = 'torres-amat-1884'

# The identity is the name *and* the checksum of the rows, not the name
# alone. The name alone is a label the importer writes, so an import run
# with --accept-checksum would have stamped a different transcription as
# this one and handed it the mappings below. The checksum is of the
# rows themselves, so it cannot be claimed.
DATASET_CHECKSUM = (
    'faecae594dbe7e4bd61f83b03176bf66d9929032d9b081808e5f6ef79f92e57d')

MISMATCH_NOTE = (
    'this database reports its Spanish text as {found} and this resolver '
    'maps {want!r}; Spanish Scripture is held back until '
    'migrations/import_spanish_bible.py --apply has run'
)

CHECKSUM_NOTE = (
    'this database names the Spanish dataset {want!r} but its rows checksum '
    'to {found}, not {expected}; the name is a label and the checksum is the '
    'rows, so the rows are not the ones these mappings describe and Spanish '
    'Scripture is held back'
)

# Which cached Spanish Scripture may be served, per surface.
#
# A cached Spanish reading or Seek passage was written by whatever resolver
# and whatever dataset were in place at the time. After a dataset
# replacement, every one of those is text nobody has re-checked: wrong
# wording where the old set was short, and wrong verses where the old
# numbering heuristic guessed. Serving it because it happens to be sitting
# in the column is the same mistake as serving the English, one step
# removed.
#
# So each surface's replacement migration records that it has run, and
# until it has, the cache is ignored and the passage is resolved live from
# the new dataset on every request. Live resolution is already correct, so
# this costs a query and never correctness. The importer clears both flags,
# which is what makes a second replacement start the cycle again.
SURFACES = ('seek', 'readings')

# --------------------------------------------------------------------------
# Chapter exceptions. shared verse -> tuple of native verses, or ABSENT.
# Only the verses that differ are listed; anything outside a listed chapter,
# and any verse of a listed chapter below its first key, is identity.
# --------------------------------------------------------------------------
CHAPTERS: dict[tuple[str, int], dict] = {
    # Our 4:12 is the tail of their 4:11:
    #   native 4:11 "...conforme os tenemos ordenado: y que os porteis
    #   modestamente con los que están fuera de la Iglesia: y que no
    #   codicieis cosa alguna de nadie."
    #   shared 4:12 "and that you walk honestly toward them that are
    #   without; and need nothing of any man's."
    ('1-thessalonians', 4): {
        'shared_last': 18,
        'note': 'their 4:11 carries our 4:11 and 4:12; the rest of the '
                'chapter runs one behind ours',
        'map': {11: (11,), 12: (11,), 13: (12,), 14: (13,), 15: (14,),
                16: (15,), 17: (16,), 18: (17,)},
    },
    # Our 2:11 is the tail of their 2:10:
    #   native 2:10 "...Por eso Dios les enviará ó permitirá que obre en
    #   ellos el artificio del error, con que crean á la mentira,"
    #   shared 2:11 "Therefore God will send them the operation of error,
    #   to believe lying:"
    ('2-thessalonians', 2): {
        'shared_last': 17,
        'note': 'their 2:10 carries our 2:10 and 2:11; the rest of the '
                'chapter runs one behind ours',
        'map': {10: (10,), 11: (10,), 12: (11,), 13: (12,), 14: (13,),
                15: (14,), 16: (15,), 17: (16,)},
    },
    # Their 29:16 is our 29:18 ("Peleará contra tu enemigo harto mejor que
    # el escudo y la lanza de un campeon"). Our 29:16, the purse and the
    # apple of the eye, and our 29:17, the reward rendered upon their heads,
    # are in no verse of their chapter 29: the whole chapter was searched.
    # Their 29:17 and 29:18 are empty slots in the Vulg scheme, so the
    # chapter realigns at 19 and ends at 35 as ours does.
    ('ecclesiasticus', 29): {
        'shared_last': 35,
        # Their 29:17 and 29:18 are empty slots in the Vulg scheme, which is
        # why the chapter has 33 rows and still ends at 35. Declared so the
        # importer's contiguity check knows these two are meant to be
        # absent rather than reporting a gap in the dataset.
        'native_absent': (17, 18),
        'note': 'our 29:16 and 29:17 are not in this edition; their 29:16 '
                'is our 29:18 and the chapter realigns from 19',
        'map': {16: ABSENT, 17: ABSENT, 18: (16,)},
    },
    # They split our 45:23 in two:
    #   native 45:23 "Jurado he por mí mismo; ha salido de mi boca una
    #   palabra justísima, y no será revocada:"
    #   native 45:24 "Es á saber: Ante mí se doblará toda rodilla, y por mi
    #   Nombre jurará toda lengua."
    ('isaie', 45): {
        'shared_last': 25,
        'note': 'they split our 45:23 into their 45:23 and 45:24, so the '
                'rest of the chapter runs one ahead of ours',
        'map': {23: (23, 24), 24: (25,), 25: (26,)},
    },
    # They split our 6:51 in two:
    #   native 6:51 "Yo soy el pan vivo, que he descendido del cielo."
    #   native 6:52 "Quien comiere de este pan, vivirá eternamente: y el pan
    #   que yo daré, es mi carne para la vida del mundo."
    ('john', 6): {
        'shared_last': 71,
        'note': 'they split our 6:51 into their 6:51 and 6:52, so the rest '
                'of the chapter runs one ahead of ours',
        'map': {51: (51, 52), **{v: (v + 1,) for v in range(52, 72)}},
    },
    # Douay 5:13–14 (salt and its savor) is one Torres Amat verse, 5:13.
    # Douay 5:35 (oaths by heaven, earth and Jerusalem) spans native 5:34–35.
    ('matthew', 5): {
        'shared_last': 48,
        'note': 'their 5:13 joins our 5:13–14, and our 5:35 spans their '
                '5:34–35. The editions realign at 5:36',
        'map': {13: (13,), 14: (13,), **{v: (v - 1,) for v in range(15, 35)},
                35: (34, 35)},
    },
    # They split our 15:10 in two:
    #   native 15:10 "...ni permitirás que tu santo experimente la corrupción."
    #   native 15:11 "Hicísteme conocer las sendas de la vida..."
    # This is the only psalm of the 150 that differs. The Psalter is
    # otherwise ours verse for verse, which is what Versification=Vulg means
    # and what the audit confirmed against the text.
    ('psalms', 15): {
        'shared_last': 10,
        'note': 'they split our 15:10 into their 15:10 and 15:11',
        'map': {10: (10, 11)},
    },
}


@dataclass
class Resolution:
    """What a shared address means in this edition.

    `pairs` is (chapter, native verse) in the order asked for, each one once.
    `absent` is the shared verses this edition does not contain.
    """
    pairs: list[tuple[int, int]] = field(default_factory=list)
    absent: list[tuple[int, int]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def partial(self) -> bool:
        """Some of what was asked for is here and some is not."""
        return bool(self.pairs) and bool(self.absent)

    @property
    def unavailable(self) -> bool:
        """None of what was asked for is in this edition."""
        return not self.pairs and bool(self.absent)

    def notice(self, lang: str = 'es') -> str:
        """The line to show the reader, or "" when nothing is missing."""
        if not self.absent:
            return ''
        return UNAVAILABLE_ES if lang == 'es' else UNAVAILABLE_EN


def edition_matches(found, checksum=None) -> tuple[bool, str]:
    """(ok, why) for the dataset this database reports.

    `found` is the name in `bible_editions_es` and `checksum` is the digest
    of the rows recorded beside it, or None when the table or the row is
    not there. Both have to match.

    The name alone was not enough. The importer writes it, so an import run
    with --accept-checksum -- which exists so a re-audited transcription can
    be approved deliberately -- would have written this name over a
    different set of rows, and the mappings below would then have been
    applied to a text they do not describe. The checksum is computed from
    the rows, so it says what the rows are rather than what they were
    called.
    """
    if found != DATASET:
        return False, MISMATCH_NOTE.format(
            found=repr(found) if found else 'nothing at all', want=DATASET)
    if checksum != DATASET_CHECKSUM:
        return False, CHECKSUM_NOTE.format(
            want=DATASET,
            found=repr(checksum) if checksum else 'nothing recorded',
            expected=DATASET_CHECKSUM[:12] + '...')
    return True, ''


def chapter_note(slug: str, chapter: int) -> str:
    entry = CHAPTERS.get((slug, chapter))
    return entry['note'] if entry else ''


def differs(slug: str, chapter: int) -> bool:
    return (slug, chapter) in CHAPTERS


def to_edition(slug: str, chapter: int, verses) -> Resolution:
    """Shared Douay addresses -> this edition's own verses.

    The order asked for is kept, and a native row reached twice is served
    once: a range that spans both halves of one of their merged verses must
    not repeat it, and must not drop it either.
    """
    out = Resolution()
    entry = CHAPTERS.get((slug, chapter))
    table = entry['map'] if entry else {}
    if entry:
        out.notes.append(f'{slug} {chapter}: {entry["note"]}')
    seen = set()
    for v in verses:
        target = table.get(v, (v,))
        if target is ABSENT:
            out.absent.append((chapter, v))
            continue
        for nv in target:
            if (chapter, nv) in seen:
                continue
            seen.add((chapter, nv))
            out.pairs.append((chapter, nv))
    return out


def to_shared(slug: str, chapter: int, verse: int) -> list[int]:
    """One of this edition's verses -> the shared address(es) it answers.

    The reverse direction, for switching language on an open passage and for
    reading a saved verse back. A merged native row answers two shared
    verses; both halves of a split answer the one shared verse.
    """
    entry = CHAPTERS.get((slug, chapter))
    if not entry:
        return [verse]
    out = [shared for shared, target in entry['map'].items()
           if target is not ABSENT and verse in target]
    return sorted(out) if out else [verse]


def shared_chapter_length(slug: str, chapter: int, native_max: int) -> int:
    """How many shared verses this chapter has, given its native length.

    Navigation and the verse picker count in shared addresses, so a split
    chapter must not offer a verse 11 of Psalm 15 and a merged one must
    still offer its last verse.

    This used to return the highest shared verse the table named, which is
    only the same thing when the table runs to the end of the chapter. In
    Sirach 29 it does not: the table covers 16 to 18 and the chapter
    realigns at 19 and runs to 35, so that returned 18 and the reader
    would have dropped verses 19 to 35 even though the dataset has them.
    Every entry now states its own last shared verse.
    """
    entry = CHAPTERS.get((slug, chapter))
    if not entry:
        return native_max
    return entry['shared_last']


def self_check() -> list[str]:
    """Problems with the tables themselves. Empty list means they are sound.

    Called by the tests and by the importer, so a table edited by hand
    cannot quietly contradict itself.
    """
    problems = []
    for (slug, chapter), entry in CHAPTERS.items():
        table = entry['map']
        if not entry.get('note'):
            problems.append(f'{slug} {chapter}: no note saying what was read')
        last = entry.get('shared_last')
        if not last:
            problems.append(f'{slug} {chapter}: no shared_last, so the reader '
                            'cannot know where the chapter ends')
        elif table and max(table) > last:
            problems.append(f'{slug} {chapter}: the table names shared verse '
                            f'{max(table)} beyond shared_last {last}')
        native = [nv for t in table.values() if t is not ABSENT for nv in t]
        if len(native) != len(set(native)) and not any(
                len([1 for t in table.values() if t is not ABSENT and nv in t]) > 1
                for nv in set(native)):
            problems.append(f'{slug} {chapter}: native verses repeat unexpectedly')
        for shared, target in table.items():
            if target is ABSENT:
                continue
            for nv in target:
                if shared not in to_shared(slug, chapter, nv):
                    problems.append(
                        f'{slug} {chapter}: shared {shared} -> native {nv} '
                        'does not come back')
        for shared in table:
            r = to_edition(slug, chapter, [shared])
            if table[shared] is ABSENT:
                if not r.unavailable:
                    problems.append(f'{slug} {chapter}:{shared} should be absent')
            elif not r.pairs:
                problems.append(f'{slug} {chapter}:{shared} resolved to nothing')
    return problems


def chapter_blocks(slug: str, chapter: int, native: dict) -> list[dict]:
    """The chapter as the reader should show it, one block per native verse.

    `native` is {native verse: text} as stored. Resolving each shared verse
    on its own and emitting a block each renders a merged native verse twice,
    word for word, because two shared verses point at the one row. So the
    walk is over shared addresses but the emitting is per native row, and a
    row already emitted is not emitted again.

    Each block carries:
        verse           the first shared address it answers, so a client
                        that only knows shared numbering keeps working
        shared_verses   every shared address it answers, so the reader can
                        be navigated to either half of a merge
        native_verses   the edition's own verse number(s) for this block
        native_label    those numbers as the edition prints them, "11" or
                        "10-11", so the Spanish reader shows the Spanish
                        edition's numbering and not ours
        text            the edition's words, joined in native order
        unavailable     true when this edition has no such verse
        failed          true when the mapping names verses this database
                        does not hold, in whole or in part

    The last two are different facts and are never merged. `unavailable` is
    true of an 1884 printing and will be true forever. `failed` means our
    own copy is short, which is a fault on our side that an import fixes.

    The first version of this walk did:

        rows = [nv for _c, nv in res.pairs if native.get(nv)]
        if not rows: continue

    which dropped a verse the database was missing out of the chapter
    without a word, and -- worse -- where the edition splits one of our
    verses across two of its own and only one half was present, built the
    block from that half and labelled it as if it were whole. A reader
    would have been shown part of a verse as the verse. Both are now
    `failed` blocks carrying the load notice.
    """
    out: list[dict] = []
    emitted: dict[int, dict] = {}
    last = shared_chapter_length(slug, chapter, max(native) if native else 0)
    for shared in range(1, last + 1):
        res = to_edition(slug, chapter, [shared])
        if res.unavailable:
            out.append({'verse': shared, 'shared_verses': [shared],
                        'native_verses': [], 'native_label': '',
                        'text': UNAVAILABLE_ES,
                        'unavailable': True, 'failed': False})
            continue
        wanted = [nv for _c, nv in res.pairs]
        rows = [nv for nv in wanted if (native.get(nv) or '').strip()]
        if len(rows) != len(wanted):
            # Our copy is short of this address, in whole or in part. A
            # half of a split verse is not the verse, so neither case
            # yields text.
            out.append({
                'verse': shared, 'shared_verses': [shared],
                'native_verses': [], 'native_label': '',
                'text': FAILED_ES, 'unavailable': False, 'failed': True,
                'missing_native': [nv for nv in wanted if nv not in rows],
            })
            continue
        first = rows[0]
        if first in emitted:
            # A merge: this shared verse is answered by a row already shown.
            # Record the address against that block instead of repeating it.
            emitted[first]['shared_verses'].append(shared)
            continue
        block = {
            'verse': shared,
            'shared_verses': [shared],
            'native_verses': rows,
            'native_label': (str(rows[0]) if len(rows) == 1
                             else f'{rows[0]}-{rows[-1]}'),
            'text': ' '.join(native[nv].strip() for nv in rows),
            # Present on every block, not only the absent ones. A client
            # reading an absent key gets undefined, which is falsy and so
            # happens to work; a key that is always there is a contract
            # rather than a coincidence.
            'unavailable': False,
            'failed': False,
        }
        out.append(block)
        for nv in rows:
            emitted[nv] = block
    return out
