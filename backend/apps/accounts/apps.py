from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"

    def ready(self):
        from django.db.models.signals import post_migrate, post_save
        from .models import User
        from .signals import ensure_default_roles, ensure_user_profile

        post_migrate.connect(ensure_default_roles, sender=self)
        post_save.connect(ensure_user_profile, sender=User)
