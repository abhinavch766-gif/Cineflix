from django.db import transaction


def ensure_default_roles(sender, **kwargs):
    """Ensure the two canonical CINEFLIX roles exist after migrations."""
    from .models import Role

    with transaction.atomic():
        Role.objects.get_or_create(
            name=Role.CUSTOMER,
            defaults={"description": "Standard moviegoer customer account"},
        )
        Role.objects.get_or_create(
            name=Role.ADMIN,
            defaults={"description": "Platform and theatre administrator account"},
        )


def ensure_user_profile(sender, instance, created, **kwargs):
    """Guarantee every User has an associated UserProfile regardless of creation path."""
    if created:
        from .models import UserProfile

        UserProfile.objects.get_or_create(user=instance)
