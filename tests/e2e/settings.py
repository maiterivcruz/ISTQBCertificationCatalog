import os

from config.settings import *  # noqa: F403

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': os.environ['E2E_DATABASE_PATH'],
    },
}
