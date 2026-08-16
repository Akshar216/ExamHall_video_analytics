from .base import *

DEBUG = True

# Database configuration for development
db_engine = os.getenv('DB_ENGINE', 'django.db.backends.sqlite3')

if 'sqlite' in db_engine:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / os.getenv('DB_NAME', 'db.sqlite3'),
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': os.getenv('DB_ENGINE', 'django.db.backends.postgresql'),
            'NAME': os.getenv('DB_NAME', 'examshield_db'),
            'USER': os.getenv('DB_USER', 'examshield_user'),
            'PASSWORD': os.getenv('DB_PASSWORD', 'examshield_pass'),
            'HOST': os.getenv('DB_HOST', 'localhost'),
            'PORT': os.getenv('DB_PORT', '5432'),
        }
    }

# Disable strict password validation in development if desired
AUTH_PASSWORD_VALIDATORS = []
