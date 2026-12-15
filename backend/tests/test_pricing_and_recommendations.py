from decimal import Decimal

import pytest
from django.utils import timezone

from apps.movies.models import Movie, MovieGenre
from apps.pricing.models import PricingRule, ShowPricing
from apps.pricing.services import DynamicPricingEngine
from apps.recommendations.services import HybridRecommendationEngine
from apps.reviews.models import Watchlist
from apps.seating.models import SeatCategory


@pytest.mark.django_db
def test_dynamic_pricing_rules_clamping_and_override(cinema_setup):
    show = cinema_setup["show"]
    std_cat = SeatCategory.objects.get(name=SeatCategory.STANDARD)

    PricingRule.objects.create(
        name="IMAX Surge",
        rule_type=PricingRule.SCREEN_TYPE,
        screen_type="IMAX",
        multiplier=Decimal("1.500"),
        min_price=Decimal("150.00"),
        max_price=Decimal("400.00"),
        priority=1,
    )

    prices = DynamicPricingEngine.compute_show_category_prices(show, persist=True)
    # 250 * 1.0 * 1.5 = 375.00
    assert prices[std_cat.id]["computed_price"] == Decimal("375.00")
    assert prices[std_cat.id]["final_price"] == Decimal("375.00")

    # Test manual admin override
    sp = ShowPricing.objects.get(show=show, category=std_cat)
    sp.manual_override_price = Decimal("299.00")
    sp.save()

    overridden = DynamicPricingEngine.compute_show_category_prices(show, persist=True)
    assert overridden[std_cat.id]["final_price"] == Decimal("299.00")
    assert overridden[std_cat.id]["is_override"] is True


@pytest.mark.django_db
def test_hybrid_recommendation_personalization_and_cold_start(cinema_setup, customer_user):
    genres = cinema_setup["genres"]
    drama_movie = Movie.objects.create(
        title="Quiet Drama Film",
        synopsis="A slow-paced drama.",
        runtime_mins=120,
        release_date=timezone.localdate(),
        language="French",
        rating_avg=Decimal("7.5"),
        popularity_score=40.0,
        status=Movie.NOW_SHOWING,
    )
    MovieGenre.objects.create(movie=drama_movie, genre=genres["drama"])

    # Cold start anonymous recommendation works
    cold_recs = HybridRecommendationEngine.recommend_for_user(user=None, limit=5)
    assert len(cold_recs) == 2

    # User watchlists Sci-Fi/Action movie -> personal affinity shifts score higher
    Watchlist.objects.create(user=customer_user, movie=cinema_setup["movie"])
    personalized = HybridRecommendationEngine.recommend_for_user(
        user=customer_user, city_id=cinema_setup["city"].id, limit=5
    )
    assert personalized[0]["movie"].id == cinema_setup["movie"].id
    assert any("Matches" in tag or "Showing" in tag for tag in personalized[0]["reason_tags"])
