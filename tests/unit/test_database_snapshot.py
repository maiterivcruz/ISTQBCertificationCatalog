import sqlite3

import pytest

from tests.database import copy_database

pytestmark = pytest.mark.unit


def test_snapshot_includes_wal_data_and_is_independent(tmp_path):
    source = tmp_path / 'source.sqlite3'
    snapshot = tmp_path / 'snapshot.sqlite3'
    with sqlite3.connect(source) as original:
        original.execute('PRAGMA journal_mode=WAL')
        original.execute('CREATE TABLE data (value TEXT)')
        original.execute("INSERT INTO data VALUES ('seed')")
        original.commit()
        copy_database(source, snapshot)
        with sqlite3.connect(snapshot) as copy:
            assert copy.execute('SELECT value FROM data').fetchall() == [('seed',)]
            copy.execute("INSERT INTO data VALUES ('test-only')")
        assert original.execute('SELECT value FROM data').fetchall() == [('seed',)]


def test_missing_source_is_not_created(tmp_path):
    source = tmp_path / 'missing.sqlite3'
    with pytest.raises(sqlite3.OperationalError):
        copy_database(source, tmp_path / 'snapshot.sqlite3')
    assert not source.exists()
