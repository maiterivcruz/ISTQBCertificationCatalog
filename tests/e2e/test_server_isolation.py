import os
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4

import pytest
from playwright.sync_api import expect

def test_local_server_uses_isolated_database(page, base_url, request):
    if os.environ.get('BASE_URL'):
        pytest.skip('External deployments do not use the local E2E database.')

    snapshot = request.getfixturevalue('e2e_database')
    marker = f'E2E isolation test question {uuid4().hex}'
    source_db = Path(__file__).resolve().parents[2] / 'db.sqlite3'
    with closing(sqlite3.connect(snapshot)) as connection:
        try:
            connection.execute(
                'INSERT INTO questions_question '
                '(text, answer, "order", exam, correct_option, certification) '
                'VALUES (?, ?, ?, ?, ?, ?)',
                (marker, '', 999999, 'A', 'a', 'ctfl'),
            )
            connection.commit()
            page.goto(f'{base_url}/exam/ctfl/A/')
            expect(page.locator('.q-stem', has_text=marker)).to_be_visible()
            with closing(sqlite3.connect(f'{source_db.resolve().as_uri()}?mode=ro', uri=True)) as source:
                assert source.execute(
                    'SELECT COUNT(*) FROM questions_question WHERE text = ?', (marker,)
                ).fetchone()[0] == 0
        finally:
            connection.execute('DELETE FROM questions_question WHERE text = ?', (marker,))
            connection.commit()
