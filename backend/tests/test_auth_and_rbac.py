import pytest
from django.urls import reverse

from apps.accounts.models import Role, User


@pytest.mark.django_db
def test_register_hashes_with_argon2_and_forces_customer_role(api_client, roles):
    resp = api_client.post(
        "/api/auth/register/",
        {
            "email": "newuser@cineflix.local",
            "full_name": "New User",
            "password": "StrongPassword!99",
            "role": "ADMIN",  # Attempt privilege escalation; must be ignored
        },
        format="json",
    )
    assert resp.status_code == 201
    assert "access" in resp.data
    assert resp.data["user"]["role"] == Role.CUSTOMER

    user = User.objects.get(email="newuser@cineflix.local")
    assert user.password.startswith("argon2$")
    assert user.role.name == Role.CUSTOMER


@pytest.mark.django_db
def test_rbac_blocks_customer_from_admin_endpoints(api_client, customer_user, admin_user):
    api_client.force_authenticate(user=customer_user)
    resp = api_client.get("/api/analytics/admin/overview/")
    assert resp.status_code == 403

    resp_movie = api_client.post(
        "/api/movies/admin/",
        {"title": "Unauthorized", "synopsis": "Nope", "runtime_mins": 100, "release_date": "2026-01-01"},
        format="json",
    )
    assert resp_movie.status_code == 403

    api_client.force_authenticate(user=admin_user)
    resp_ok = api_client.get("/api/analytics/admin/overview/")
    assert resp_ok.status_code == 200
    assert "kpis" in resp_ok.data
