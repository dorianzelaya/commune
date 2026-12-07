"""The one place that says scripture_passages is no longer seeded.

The curated Seek collection used to be built by three seed scripts, each
carrying its own hand-written citation list and inserting whatever was not
already in the table. That is how it reached 1,237 rows. It is now the
approved 747 of the editorial manifest, written by
migrations/replace_seek_collection.py from our own Bible tables and
validated against the manifest before a word is committed.

So the citation lists in those scripts are a record of how the collection
used to be built, not a way to build it. Any of them run again against a
replaced collection would put the obsolete rows back -- and
seed_struggle_passages.py would do worse than that: it opens by deleting
every row whose reference begins "Psalm ", which on the approved
collection is 78 of the 747 selections, and then re-adds its own.

Nothing calls them automatically. main.py only calls
Base.metadata.create_all, which creates tables and inserts nothing, and no
Procfile, start command or deploy hook runs a seeder. The risk is a person
at a console reaching for a familiar command, which is a real risk and the
only one, so the refusal is in the scripts rather than in a wrapper
somebody could step around.

The refusal is unconditional. Making it conditional on a marker would
leave the one case that cannot check itself -- a fresh, empty database,
where there is no marker to read and a seeder would happily build the
obsolete collection from scratch.
"""

HOW = (
    'python3 migrations/replace_seek_collection.py                   # read-only\n'
    '    python3 migrations/replace_seek_collection.py \\\n'
    '        --write-plan migrations/approved-seek-collection.json   # read-only\n'
    '    python3 migrations/replace_seek_collection.py \\\n'
    '        --approved migrations/approved-seek-collection.json --apply'
)


def refuse(script, what='the Seek Scripture collection'):
    """Raise SystemExit explaining why this script no longer writes.

    Returns nothing; it always raises. Called before any database work, so
    a refused script cannot have written a row before saying so.
    """
    raise SystemExit(
        f'\n{script} does not write {what} any more.\n\n'
        '  The collection is the approved 747 selections of the editorial\n'
        '  manifest, and it is built from our own bible_verses and\n'
        '  bible_verses_es by a guarded migration. The citation list in\n'
        '  this file is the obsolete 1,237-row collection: running it\n'
        '  would add rows nobody selected, and this script in particular\n'
        '  would first delete every psalm selection in the approved set.\n\n'
        '  To build or rebuild the collection:\n\n'
        f'    {HOW}\n\n'
        '  Nothing was read and nothing was written.\n')
