import sqlite3
from pathlib import Path
from datetime import date
from decimal import Decimal

import jdatetime
from django.conf import settings
from django.db import transaction as db_transaction
from finance.models import Transaction


def main():
    # Flask transaction ID -> Django transaction ID
    id_map = {29: 3, 30: 4, 34: 5, 35: 6, 36: 7}

    source_path = Path(settings.BASE_DIR).parent / 'data' / 'finance.db'
    source = sqlite3.connect(
        source_path.resolve().as_uri() + '?mode=ro',
        uri=True,
    )
    source.row_factory = sqlite3.Row

    try:
        rows = source.execute('''
            SELECT t.id, t.title, t.amount, t.type, t.date,
                   u.username
            FROM transactions AS t
            JOIN users AS u ON u.id = t.user_id
            ORDER BY t.id
        ''').fetchall()
    finally:
        source.close()

    if {row['id'] for row in rows} != set(id_map):
        raise RuntimeError('Source transaction IDs differ; nothing changed.')

    # Create a fresh SQLite backup before changing Django data.
    target_path = Path(settings.DATABASES['default']['NAME']).resolve()
    from datetime import datetime
    stamp = datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    backup_path = target_path.with_name(
        f'db-before-date-fix-{stamp}.sqlite3'
    )
    source_db = sqlite3.connect(
        target_path.as_uri() + '?mode=ro', uri=True
    )
    try:
        backup_db = sqlite3.connect(str(backup_path))
        try:
            source_db.backup(backup_db)
        finally:
            backup_db.close()
    finally:
        source_db.close()
    print(f'Backup saved: {backup_path}')

    changes = []

    with db_transaction.atomic():
        for row in rows:
            item = Transaction.objects.select_related('user').get(
                pk=id_map[row['id']]
            )

            matches = (
                item.user.username == row['username']
                and item.title == row['title']
                and item.amount == Decimal(str(row['amount']))
                and item.transaction_type == row['type']
            )
            if not matches:
                raise RuntimeError(
                    f'Data mismatch for Django ID {item.pk}; rolled back.'
                )

            year, month, day = map(int, row['date'].split('/'))
            correct_date = jdatetime.date(year, month, day).togregorian()

            if item.date not in (date(2026, 12, 6), correct_date):
                raise RuntimeError(
                    f'Unexpected date for ID {item.pk}; rolled back.'
                )

            previous_date = item.date
            item.date = correct_date
            item.save(update_fields=['date'])
            changes.append((item.pk, previous_date, correct_date))

        # Verify saved values before committing the transaction.
        for pk, previous_date, correct_date in changes:
            saved_date = Transaction.objects.values_list(
                'date', flat=True
            ).get(pk=pk)
            if saved_date != correct_date:
                raise RuntimeError(f'Verification failed for ID {pk}.')

    print('SUCCESS: All 5 transaction dates verified and committed.')
    for pk, previous_date, correct_date in changes:
        print(f'ID {pk}: {previous_date} -> {correct_date}')


main()
