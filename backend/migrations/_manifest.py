"""The approved-manifest pattern, once, for the Spanish replacements.

The English migrations settled this shape over several rounds: a dry run
writes a manifest, a person reads it, and the apply does only what the
manifest says and refuses anything whose data has moved since. Writing it a
third and fourth time by hand would be how the Spanish side ends up with a
weaker version of it, so both Spanish replacements use this.

A manifest entry names the row, the citation it was reviewed under, the text
the row is expected to be holding now, and the exact replacement. The apply
checks the citation and the expected text before writing, carries both into
the UPDATE's WHERE clause, requires a rowcount of exactly 1, and rolls the
whole run back on any surprise.
"""
import json

REQUIRED = ('key', 'reference', 'expected_current', 'replacement')


class Refused(SystemExit):
    """The manifest cannot be trusted against this database."""


def write(path, entries, what):
    """Write a reviewable manifest. `entries` are dicts with REQUIRED keys."""
    with open(path, 'w') as fh:
        json.dump({'reviewed': what,
                   'note': 'read every entry before passing this to --approved',
                   'entries': entries}, fh, indent=1, ensure_ascii=False)
    return len(entries)


def load(path):
    """{key: (expected, replacement, reference)}, or Refused."""
    try:
        with open(path) as fh:
            data = json.load(fh)
    except OSError as e:
        raise Refused(f'{path}: {e.strerror}. Write one with '
                      '--write-manifest, read it, then pass it here.')
    except ValueError as e:
        raise Refused(f'{path} is not a manifest: {e}')
    if isinstance(data, dict) and 'entries' not in data:
        raise Refused(f'{path} has no "entries" list.')
    entries = data['entries'] if isinstance(data, dict) else data
    out = {}
    for i, r in enumerate(entries):
        missing = [k for k in REQUIRED if k != 'expected_current'
                   and not str(r.get(k, '')).strip()]
        if 'expected_current' not in r:
            missing.append('expected_current')
        if missing:
            raise Refused(f'{path}: entry {i} is missing '
                          f'{", ".join(missing)}.')
        if (r['expected_current'] or '').strip() == r['replacement'].strip():
            raise Refused(f'{path}: entry {i} ({r["key"]}) replaces the text '
                          'with itself.')
        key = str(r['key'])
        if key in out:
            raise Refused(f'{path}: {key} appears twice. Two entries for one '
                          'row means one of them was not reviewed against '
                          'the other.')
        out[key] = (r['expected_current'] or '', r['replacement'],
                    r['reference'])
    return out


def clear(approved, key, reference, stored, replacement):
    """(ok, why) for one row against the manifest.

    All three have to match: the citation it was reviewed under, the text it
    expects to find, and **the replacement itself**. The first version
    checked the first two and ignored the third, which left the approval
    meaningless: whatever the script recomputed at apply time was written,
    so a change to the resolver or the dataset between the review and the
    apply would write text nobody had read.
    """
    key = str(key)
    if approved is None:
        return False, ('no approved manifest was given, so nothing is '
                       'written; see --approved')
    if key not in approved:
        return False, 'not on the approved manifest'
    want_before, want_replacement, want_ref = approved[key]
    if want_ref.strip() != (reference or '').strip():
        return False, (f'the manifest was reviewed under {want_ref!r} and '
                       f'this row now cites {reference!r}')
    if want_before.strip() != (stored or '').strip():
        return False, ('the stored text is not what the manifest expects, so '
                       'it was written against other data')
    if want_replacement.strip() != (replacement or '').strip():
        return False, ('the replacement this run computes is not the one the '
                       'manifest approved, so something changed after the '
                       'review: re-run the dry run and read it again')
    return True, ''
