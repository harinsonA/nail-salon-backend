from django.db import connection

from apps.settings.preferences.registry import APP_SENTRY_TEST


class SentryTest:
    DEMO_SCHEMA = "demo"

    @classmethod
    def is_demo(cls) -> bool:
        return connection.schema_name == cls.DEMO_SCHEMA

    @classmethod
    def enabled(cls) -> bool:
        return cls.is_demo() and APP_SENTRY_TEST.is_enabled()
