"""Test setup.

Importing a router pulls in database.py, which builds an engine at import
time from DATABASE_URL. The tests here exercise pure citation logic and
never open a connection, so a throwaway URL is enough to let the import
succeed. It is only set when the environment does not already carry one, so
running the suite can never point at a real database by accident.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault('DATABASE_URL', 'sqlite://')

import pytest                                              # noqa: E402
from sqlalchemy import create_engine, text as sql          # noqa: E402
from sqlalchemy.orm import sessionmaker                    # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


@pytest.fixture(scope='session')
def scripture_db():
    """A small bible_verses table holding real text from our own edition.

    Enough chapters to exercise the verification flag, which compares the
    words about to be served against the verses the mapping points at. The
    text is the real thing rather than filler, so a test that says Matthew
    5:4 should read "Blessed are they that mourn" is checking the mapping
    and not just the plumbing.
    """
    with open(os.path.join(HERE, 'fixture_verses.json')) as fh:
        data = json.load(fh)
    engine = create_engine('sqlite://')
    with engine.begin() as con:
        con.execute(sql('create table bible_verses (book_slug text, '
                        'book_title text, chapter_num int, verse_num int, text text)'))
        for slug, chapters in data.items():
            for chapter, verses in chapters.items():
                for verse, body in verses.items():
                    con.execute(sql(
                        'insert into bible_verses values (:s, :t, :c, :v, :x)'),
                        {'s': slug, 't': slug.title(), 'c': int(chapter),
                         'v': int(verse), 'x': body})
    return sessionmaker(bind=engine)()
