"""Inspect a staged Saints & Feasts calendar in a PostgreSQL read-only transaction."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import sys

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from saints_feasts.calendar import InvalidCalendar, project_release  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('release', help='SHA-256 of the imported draft archive')
    parser.add_argument('--write-review', type=Path, help='Save the private calendar review JSON')
    args = parser.parse_args()
    url = os.getenv('SAINTS_FEASTS_DATABASE_URL')
    if not url or not re.fullmatch(r'[a-f0-9]{64}', args.release):
        parser.error('Set SAINTS_FEASTS_DATABASE_URL and give the imported archive SHA-256.')

    engine = create_engine(url, hide_parameters=True)
    try:
        if engine.dialect.name != 'postgresql':
            raise InvalidCalendar('Saints & Feasts calendar projection requires PostgreSQL')
        with engine.begin() as connection:
            connection.execute(text('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY'))
            days = project_release(connection, args.release)
        totals = Counter(f'{day["profile"]}/{day["lang"]}' for day in days
                         if day['obligation']['general'])
        summary = dict(visibility='draft_review_only', release_id=args.release,
                       localized_profile_days=len(days), obligation_dates=dict(totals))
        if args.write_review:
            with args.write_review.open('x', encoding='utf-8') as review:
                json.dump(dict(summary=summary, days=days), review, ensure_ascii=False)
        print(json.dumps(summary, indent=2))
    except (InvalidCalendar, OSError, SQLAlchemyError) as error:
        parser.exit(1, f'Saints & Feasts calendar review stopped: {error}\n')
    finally:
        engine.dispose()


if __name__ == '__main__':
    main()
