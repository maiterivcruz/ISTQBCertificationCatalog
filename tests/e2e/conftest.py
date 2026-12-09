import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import pytest

from tests.database import copy_database

ROOT = Path(__file__).resolve().parents[2]
E2E_DIR = Path(__file__).resolve().parent


def pytest_collection_modifyitems(items):
    for item in items:
        if item.path.is_relative_to(E2E_DIR):
            item.add_marker(pytest.mark.e2e)


def _free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


@pytest.fixture(scope='session')
def e2e_database(tmp_path_factory):
    db_copy = tmp_path_factory.mktemp('e2e-db') / 'test.sqlite3'
    copy_database(ROOT / 'db.sqlite3', db_copy)
    return db_copy


@pytest.fixture(scope='session')
def base_url(request):
    """Target of the browser tests.

    Set BASE_URL to run against an existing deployment (e.g. the Render URL);
    otherwise a local server is started using a temporary database snapshot.
    """
    external = os.environ.get('BASE_URL')
    if external:
        yield external.rstrip('/')
        return

    db_copy = request.getfixturevalue('e2e_database')
    port = _free_port()
    env = {**os.environ, 'SECRET_KEY': 'e2e-only-secret-key', 'DEBUG': 'True',
           'ALLOWED_HOSTS': 'localhost,127.0.0.1',
           'DJANGO_SETTINGS_MODULE': 'tests.e2e.settings',
           'E2E_DATABASE_PATH': str(db_copy)}
    with tempfile.TemporaryFile(mode='w+t') as log:
        proc = subprocess.Popen(
            [sys.executable, 'manage.py', 'runserver', '--noreload', f'127.0.0.1:{port}'],
            cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        url = f'http://127.0.0.1:{port}'
        try:
            for _ in range(50):
                if proc.poll() is not None:
                    break
                try:
                    with urllib.request.urlopen(url, timeout=1):
                        break
                except OSError:
                    time.sleep(0.2)
            else:
                log.seek(0)
                raise RuntimeError(f'Local server did not start:\n{log.read()}')
            if proc.poll() is not None:
                log.seek(0)
                raise RuntimeError(f'Local server exited during startup:\n{log.read()}')
            yield url
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=10)


@pytest.fixture(scope='session')
def browser_context_args(browser_context_args):
    return {**browser_context_args, 'viewport': {'width': 1280, 'height': 900}}
