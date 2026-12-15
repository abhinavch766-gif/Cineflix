from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.food.models import FoodCategory, FoodItem
from apps.movies.models import Genre, Movie, MovieGenre
from apps.seating.models import SeatCategory
from apps.seating.services import generate_screen_layout
from apps.shows.models import Show
from apps.shows.services import materialize_show_seats
from apps.theatres.models import City, Screen, Theatre


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def roles(db):
    cust, _ = Role.objects.get_or_create(name=Role.CUSTOMER)
    adm, _ = Role.objects.get_or_create(name=Role.ADMIN)
    return {"customer": cust, "admin": adm}


@pytest.fixture
def customer_user(db, roles):
    return User.objects.create_user(
        email="cust1@test.local",
        password="TestPassword@123",
        full_name="Test Customer One",
        role=roles["customer"],
    )


@pytest.fixture
def second_customer(db, roles):
    return User.objects.create_user(
        email="cust2@test.local",
        password="TestPassword@123",
        full_name="Test Customer Two",
        role=roles["customer"],
    )


@pytest.fixture
def admin_user(db, roles):
    return User.objects.create_superuser(
        email="admin@test.local",
        password="AdminPassword@123",
        full_name="Test Admin",
    )


@pytest.fixture
def cinema_setup(db):
    city = City.objects.create(name="TestMumbai", state="Maharashtra")
    theatre = Theatre.objects.create(
        city=city,
        name="CINEFLIX Test Plaza",
        address="100 Cinema Ave",
        amenities=["IMAX", "Dolby Atmos"],
    )
    screen = Screen.objects.create(
        theatre=theatre,
        name="Audi 1",
        screen_type=Screen.TYPE_IMAX,
        total_rows=5,
        total_cols=8,
    )
    SeatCategory.objects.get_or_create(
        name=SeatCategory.STANDARD,
        defaults={"display_name": "Standard", "base_multiplier": Decimal("1.00"), "display_order": 1},
    )
    SeatCategory.objects.get_or_create(
        name=SeatCategory.PREMIUM,
        defaults={"display_name": "Premium", "base_multiplier": Decimal("1.35"), "display_order": 2},
    )
    SeatCategory.objects.get_or_create(
        name=SeatCategory.RECLINER,
        defaults={"display_name": "Recliner", "base_multiplier": Decimal("1.85"), "display_order": 3},
    )
    generate_screen_layout(screen)

    scifi = Genre.objects.create(name="Sci-Fi")
    action = Genre.objects.create(name="Action")
    drama = Genre.objects.create(name="Drama")

    movie = Movie.objects.create(
        title="Test Cosmic Odyssey",
        synopsis="An epic space journey.",
        runtime_mins=150,
        release_date=timezone.localdate(),
        language="English",
        rating_avg=Decimal("8.8"),
        popularity_score=95.0,
        status=Movie.NOW_SHOWING,
    )
    MovieGenre.objects.create(movie=movie, genre=scifi)
    MovieGenre.objects.create(movie=movie, genre=action)

    start = timezone.now() + timedelta(days=1, hours=2)
    show = Show.objects.create(
        movie=movie,
        screen=screen,
        start_time=start,
        end_time=start + timedelta(minutes=170),
        base_price=Decimal("250.00"),
        language="English",
        format="IMAX",
    )
    materialize_show_seats(show)

    food_cat = FoodCategory.objects.create(name="Combos", display_order=1)
    food_item = FoodItem.objects.create(
        theatre=theatre,
        category=food_cat,
        name="Large Popcorn Combo",
        price=Decimal("350.00"),
        is_combo=True,
        stock_qty=15,
        low_stock_threshold=5,
    )
    return {
        "city": city,
        "theatre": theatre,
        "screen": screen,
        "movie": movie,
        "genres": {"scifi": scifi, "action": action, "drama": drama},
        "show": show,
        "food_item": food_item,
    }
