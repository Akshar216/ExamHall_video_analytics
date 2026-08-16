"""
Config package initialization.
"""
# Import celery application so it's loaded when Django starts
try:
    from .celery import app as celery_app
    __all__ = ('celery_app',)
except Exception:
    pass
