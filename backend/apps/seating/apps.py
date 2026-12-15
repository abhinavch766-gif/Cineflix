from django.apps import AppConfig


class SeatingConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.seating"

    def ready(self):
        from django.db.models.signals import post_migrate
        from .signals import ensure_default_seat_categories

        post_migrate.connect(ensure_default_seat_categories, sender=self)
