import datetime
import random
import uuid
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.analytics.services import log_admin_action
from apps.bookings.models import Booking
from apps.bookings.services import BookingService
from apps.food.models import FoodCategory, FoodItem
from apps.movies.models import Genre, Movie, MovieGenre
from apps.payments.services import SimulatedPaymentService
from apps.pricing.models import PricingRule
from apps.reviews.models import Review, Watchlist
from apps.seating.models import SeatCategory
from apps.seating.services import SeatReservationEngine, generate_screen_layout
from apps.shows.models import Show, ShowSeat
from apps.shows.services import materialize_show_seats
from apps.theatres.models import City, Screen, Theatre


MOVIES_DATA = [
    {
        "title": "Dune: Part Two",
        "tagline": "Long live the fighters.",
        "synopsis": "Paul Atreides unites with Chani and the Fremen while seeking revenge against the conspirators who destroyed his family.",
        "runtime_mins": 166,
        "release_date": "2026-03-01",
        "language": "English",
        "certification": "UA",
        "director": "Denis Villeneuve",
        "cast_list": ["Timothée Chalamet", "Zendaya", "Rebecca Ferguson", "Javier Bardem"],
        "poster_url": "https://image.tmdb.org/t/p/w500/1pdfLvkbY9ohJlCjQH2CZjjYVvJ.jpg",
        "backdrop_url": "https://image.tmdb.org/t/p/w1280/xOMo8BRK7PfcJv9JCnx7s5hj0PX.jpg",
        "trailer_url": "https://www.youtube.com/watch?v=Way9Dexny3w",
        "rating_avg": 8.7,
        "popularity_score": 98.5,
        "status": Movie.NOW_SHOWING,
        "is_featured": True,
        "genres": ["Science Fiction", "Adventure", "Action"],
    },
    {
        "title": "Interstellar: IMAX Revival",
        "tagline": "Mankind was born on Earth. It was never meant to die here.",
        "synopsis": "A team of explorers travel through a wormhole in space in an attempt to ensure humanity's survival.",
        "runtime_mins": 169,
        "release_date": "2026-02-14",
        "language": "English",
        "certification": "UA",
        "director": "Christopher Nolan",
        "cast_list": ["Matthew McConaughey", "Anne Hathaway", "Jessica Chastain"],
        "poster_url": "https://image.tmdb.org/t/p/w500/gEU2QniE6E77NI6lCU6MxlNBvIx.jpg",
        "backdrop_url": "https://image.tmdb.org/t/p/w1280/rAiYTfKGqDCRIIqo664sY9XZIvQ.jpg",
        "trailer_url": "https://www.youtube.com/watch?v=zSWdZVtXT7E",
        "rating_avg": 9.1,
        "popularity_score": 95.0,
        "status": Movie.NOW_SHOWING,
        "is_featured": True,
        "genres": ["Science Fiction", "Drama", "Adventure"],
    },
    {
        "title": "Kalki 2898 AD",
        "tagline": "The beginning of a new era.",
        "synopsis": "Set in a futuristic dystopian Kashi, a modern-day avatar of Vishnu descends to protect the world from dark forces.",
        "runtime_mins": 181,
        "release_date": "2026-06-27",
        "language": "Hindi",
        "certification": "UA",
        "director": "Nag Ashwin",
        "cast_list": ["Prabhas", "Amitabh Bachchan", "Kamal Haasan", "Deepika Padukone"],
        "poster_url": "https://image.tmdb.org/t/p/w500/o8XSR1SONnjcsv84NRu6Mwsl5io.jpg",
        "backdrop_url": "https://image.tmdb.org/t/p/w1280/9l1eZiJHmhr5jIlthMdJN5WYoff.jpg",
        "trailer_url": "https://www.youtube.com/watch?v=kQDd1AhGIHk",
        "rating_avg": 8.3,
        "popularity_score": 92.4,
        "status": Movie.NOW_SHOWING,
        "is_featured": True,
        "genres": ["Science Fiction", "Action", "Thriller"],
    },
    {
        "title": "Oppenheimer",
        "tagline": "The world forever changes.",
        "synopsis": "The story of American scientist J. Robert Oppenheimer and his role in the development of the atomic bomb.",
        "runtime_mins": 180,
        "release_date": "2026-01-20",
        "language": "English",
        "certification": "A",
        "director": "Christopher Nolan",
        "cast_list": ["Cillian Murphy", "Emily Blunt", "Robert Downey Jr.", "Matt Damon"],
        "poster_url": "https://image.tmdb.org/t/p/w500/8Gxv8gSFCU0XGDykEGv7zR1n2ua.jpg",
        "backdrop_url": "https://image.tmdb.org/t/p/w1280/fm6KqXpk3M2HVveHwCrBSSBaO0V.jpg",
        "trailer_url": "https://www.youtube.com/watch?v=uYPbbksJxIg",
        "rating_avg": 8.9,
        "popularity_score": 90.2,
        "status": Movie.NOW_SHOWING,
        "is_featured": False,
        "genres": ["Drama", "Thriller", "History"],
    },
    {
        "title": "Spider-Man: Across the Spider-Verse",
        "tagline": "It's how you wear the mask that matters.",
        "synopsis": "Miles Morales catapults across the Multiverse, where he encounters a team of Spider-People charged with protecting its very existence.",
        "runtime_mins": 140,
        "release_date": "2026-05-10",
        "language": "English",
        "certification": "U",
        "director": "Joaquim Dos Santos",
        "cast_list": ["Shameik Moore", "Hailee Steinfeld", "Oscar Isaac"],
        "poster_url": "https://image.tmdb.org/t/p/w500/8Vt6mWEReuy4Of61Lnj5Xj704m8.jpg",
        "backdrop_url": "https://image.tmdb.org/t/p/w1280/4HodYYKEIsGOdinkGi2Ucz6X9i0.jpg",
        "trailer_url": "https://www.youtube.com/watch?v=cqGjhVJWtEg",
        "rating_avg": 8.8,
        "popularity_score": 88.7,
        "status": Movie.NOW_SHOWING,
        "is_featured": False,
        "genres": ["Animation", "Action", "Adventure"],
    },
    {
        "title": "Vikram",
        "tagline": "Once upon a time there lived a ghost.",
        "synopsis": "A black-ops investigator uncovers a massive drug syndicate while hunting down masked vigilantes.",
        "runtime_mins": 175,
        "release_date": "2026-04-03",
        "language": "Tamil",
        "certification": "UA",
        "director": "Lokesh Kanagaraj",
        "cast_list": ["Kamal Haasan", "Vijay Sethupathi", "Fahadh Faasil"],
        "poster_url": "https://image.tmdb.org/t/p/w500/o11aBHj4gFkTPgh6zsLHPq67b0b.jpg",
        "backdrop_url": "https://image.tmdb.org/t/p/w1280/9BBTo63ANSmhC4e6r62OJFuK2GL.jpg",
        "trailer_url": "https://www.youtube.com/watch?v=OKBMCL-frPU",
        "rating_avg": 8.5,
        "popularity_score": 86.1,
        "status": Movie.NOW_SHOWING,
        "is_featured": False,
        "genres": ["Action", "Thriller", "Crime"],
    },
    {
        "title": "Inside Out 2",
        "tagline": "Make room for new emotions.",
        "synopsis": "Joy, Sadness, Anger, Fear and Disgust must adapt when Anxiety, Envy, Ennui and Embarrassment move into Riley's mind.",
        "runtime_mins": 96,
        "release_date": "2026-06-14",
        "language": "English",
        "certification": "U",
        "director": "Kelsey Mann",
        "cast_list": ["Amy Poehler", "Maya Hawke", "Kensington Tallman"],
        "poster_url": "https://image.tmdb.org/t/p/w500/vpnVM9B6NMmQpWeZvzLvDESb2QY.jpg",
        "backdrop_url": "https://image.tmdb.org/t/p/w1280/xg27NrXi7VXCGUr7MG75UqLl6Vg.jpg",
        "trailer_url": "https://www.youtube.com/watch?v=LEjhY15eCx0",
        "rating_avg": 8.1,
        "popularity_score": 84.5,
        "status": Movie.NOW_SHOWING,
        "is_featured": False,
        "genres": ["Animation", "Comedy", "Family"],
    },
    {
        "title": "Jawan",
        "tagline": "Ready ah?",
        "synopsis": "A man driven by a personal vendetta sets out to rectify the wrongs in society while keeping a promise made years ago.",
        "runtime_mins": 169,
        "release_date": "2026-07-07",
        "language": "Hindi",
        "certification": "UA",
        "director": "Atlee",
        "cast_list": ["Shah Rukh Khan", "Nayanthara", "Vijay Sethupathi"],
        "poster_url": "https://image.tmdb.org/t/p/w500/jFt1gS4BGHlK8xt76Y81Alp4dbt.jpg",
        "backdrop_url": "https://image.tmdb.org/t/p/w1280/ctMserH8g2SeOAnCw5gFjdQF8mo.jpg",
        "trailer_url": "https://www.youtube.com/watch?v=COv52Qyctws",
        "rating_avg": 7.9,
        "popularity_score": 83.2,
        "status": Movie.NOW_SHOWING,
        "is_featured": False,
        "genres": ["Action", "Thriller", "Drama"],
    },
    {
        "title": "RRR",
        "tagline": "Rise, Roar, Revolt.",
        "synopsis": "A fearless revolutionary and an officer in the British force forge an unforgettable friendship before colliding on opposing sides.",
        "runtime_mins": 187,
        "release_date": "2026-03-25",
        "language": "Telugu",
        "certification": "UA",
        "director": "S. S. Rajamouli",
        "cast_list": ["N. T. Rama Rao Jr.", "Ram Charan", "Alia Bhatt"],
        "poster_url": "https://image.tmdb.org/t/p/w500/nEufeZlyAOLqO2brrs0yeF1lgXO.jpg",
        "backdrop_url": "https://image.tmdb.org/t/p/w1280/i0Y0wP8H6SRgjr6QmuwbtQbS24D.jpg",
        "trailer_url": "https://www.youtube.com/watch?v=f_vbAtFSEc0",
        "rating_avg": 8.6,
        "popularity_score": 82.0,
        "status": Movie.NOW_SHOWING,
        "is_featured": False,
        "genres": ["Action", "Drama", "History"],
    },
    {
        "title": "The Batman",
        "tagline": "Unmask the truth.",
        "synopsis": "When a sadistic serial killer begins murdering key political figures in Gotham, Batman investigates the city's hidden corruption.",
        "runtime_mins": 176,
        "release_date": "2026-08-01",
        "language": "English",
        "certification": "UA",
        "director": "Matt Reeves",
        "cast_list": ["Robert Pattinson", "Zoë Kravitz", "Paul Dano"],
        "poster_url": "https://image.tmdb.org/t/p/w500/74xTEgt7R36Fpooo50r9T25onhq.jpg",
        "backdrop_url": "https://image.tmdb.org/t/p/w1280/b0PlSFdDwbyK0cf5RxwDpaOJQvQ.jpg",
        "trailer_url": "https://www.youtube.com/watch?v=mqqft2x_Aa4",
        "rating_avg": 8.2,
        "popularity_score": 80.4,
        "status": Movie.NOW_SHOWING,
        "is_featured": False,
        "genres": ["Crime", "Mystery", "Action"],
    },
    {
        "title": "12th Fail",
        "tagline": "Restart.",
        "synopsis": "Based on a true story, Manoj Kumar Sharma battles extreme poverty and setbacks to pursue his dream of clearing the UPSC exam.",
        "runtime_mins": 147,
        "release_date": "2026-05-22",
        "language": "Hindi",
        "certification": "U",
        "director": "Vidhu Vinod Chopra",
        "cast_list": ["Vikrant Massey", "Medha Shankr"],
        "poster_url": "https://image.tmdb.org/t/p/w500/eebUPRI4Z5e1Z7Hev4JZAwMIFkX.jpg",
        "backdrop_url": "https://image.tmdb.org/t/p/w1280/yDHYTfA3R0jFYba16jBB1ef8oIt.jpg",
        "trailer_url": "https://www.youtube.com/watch?v=WeMJo701mvQ",
        "rating_avg": 9.0,
        "popularity_score": 79.6,
        "status": Movie.NOW_SHOWING,
        "is_featured": False,
        "genres": ["Drama", "Family"],
    },
    {
        "title": "Avatar: Fire and Ash",
        "tagline": "Return to Pandora.",
        "synopsis": "Jake Sully and Neytiri encounter a fierce new Na'vi clan inhabiting the volcanic regions of Pandora.",
        "runtime_mins": 185,
        "release_date": "2027-02-19",
        "language": "English",
        "certification": "UA",
        "director": "James Cameron",
        "cast_list": ["Sam Worthington", "Zoe Saldaña", "Sigourney Weaver"],
        "poster_url": "https://image.tmdb.org/t/p/w500/t6HIqrRAclMCA60NsSmeqe9RmNV.jpg",
        "backdrop_url": "https://image.tmdb.org/t/p/w1280/s16H6tpK2utvwDtzZ8Qy4qm5Emw.jpg",
        "trailer_url": "https://www.youtube.com/watch?v=d9MyW72ELq0",
        "rating_avg": 8.4,
        "popularity_score": 91.0,
        "status": Movie.UPCOMING,
        "is_featured": False,
        "genres": ["Science Fiction", "Adventure", "Action"],
    },
    {
        "title": "Project Hail Mary",
        "tagline": "Alone in space, humanity's last hope.",
        "synopsis": "An astronaut awakens on a spacecraft light-years from home with no memory and must save Earth from an extinction-level solar crisis.",
        "runtime_mins": 152,
        "release_date": "2027-03-20",
        "language": "English",
        "certification": "UA",
        "director": "Phil Lord",
        "cast_list": ["Ryan Gosling", "Sandra Hüller"],
        "poster_url": "https://image.tmdb.org/t/p/w500/qNBAXBIQlnOThrVvA6mA2B5ggV6.jpg",
        "backdrop_url": "https://image.tmdb.org/t/p/w1280/8ZTVqvKDQ8emSGUEMjsS4yHAwrp.jpg",
        "trailer_url": "https://www.youtube.com/watch?v=m08TxIsFTRI",
        "rating_avg": 8.5,
        "popularity_score": 77.2,
        "status": Movie.UPCOMING,
        "is_featured": False,
        "genres": ["Science Fiction", "Mystery", "Drama"],
    },
    {
        "title": "Dune: Messiah",
        "tagline": "Every empire has its reckoning.",
        "synopsis": "Twelve years into his reign as Emperor, Paul Muad'Dib Atreides confronts conspiracies within the Imperium and the cost of prescience.",
        "runtime_mins": 168,
        "release_date": "2027-04-16",
        "language": "English",
        "certification": "UA",
        "director": "Denis Villeneuve",
        "cast_list": ["Timothée Chalamet", "Zendaya", "Florence Pugh"],
        "poster_url": "https://image.tmdb.org/t/p/w500/d5NXSklXo0qyIYkgV94XAgMIckC.jpg",
        "backdrop_url": "https://image.tmdb.org/t/p/w1280/jYEW5xZkZk2WTrdbMGAPFuBqbDc.jpg",
        "trailer_url": "https://www.youtube.com/watch?v=8g18jFHCLXk",
        "rating_avg": 8.8,
        "popularity_score": 89.4,
        "status": Movie.UPCOMING,
        "is_featured": False,
        "genres": ["Science Fiction", "Drama"],
    },
]

CITIES_AND_THEATRES = [
    ("Mumbai", "Maharashtra", [
        ("CINEFLIX IMAX Lower Parel", "High Street Phoenix, Lower Parel, Mumbai", "400013", ["IMAX Laser", "Dolby Atmos", "Recliner Lounge", "Gourmet F&B"]),
        ("CINEFLIX Luxe Bandra", "Linking Road, Bandra West, Mumbai", "400050", ["Dolby Atmos", "Recliner Lounge", "Valet Parking"]),
        ("CINEFLIX Megaplex Andheri", "Infiniti Mall, Andheri West, Mumbai", "400053", ["4DX", "Dolby Atmos", "Arcade"]),
    ]),
    ("Bengaluru", "Karnataka", [
        ("CINEFLIX Gold Koramangala", "Forum Mall, Koramangala, Bengaluru", "560095", ["IMAX Laser", "Dolby Atmos", "Recliner Lounge"]),
        ("CINEFLIX Onyx Whitefield", "Phoenix Marketcity, Whitefield, Bengaluru", "560048", ["4DX", "Dolby Atmos", "Food Court"]),
        ("CINEFLIX Central Indiranagar", "100 Feet Road, Indiranagar, Bengaluru", "560038", ["Dolby Atmos", "Wheelchair Access"]),
    ]),
    ("Delhi NCR", "Delhi", [
        ("CINEFLIX Director's Cut Vasant Kunj", "Ambience Mall, Vasant Kunj, New Delhi", "110070", ["IMAX Laser", "Recliner Lounge", "Fine Dining"]),
        ("CINEFLIX Metroplex Saket", "Select Citywalk, Saket, New Delhi", "110017", ["Dolby Atmos", "4DX", "Valet Parking"]),
        ("CINEFLIX CyberHub Gurugram", "DLF CyberHub, Gurugram", "122002", ["IMAX Laser", "Dolby Atmos", "Food Court"]),
    ]),
    ("Hyderabad", "Telangana", [
        ("CINEFLIX AMB Jubilee Hills", "Jubilee Hills Road No. 36, Hyderabad", "500033", ["IMAX Laser", "Dolby Atmos", "Recliner Lounge"]),
        ("CINEFLIX Nexus Kukatpally", "Nexus Mall, Kukatpally, Hyderabad", "500072", ["4DX", "Dolby Atmos"]),
    ]),
    ("Pune", "Maharashtra", [
        ("CINEFLIX Pavilion Koregaon Park", "Senapati Bapat Road, Pune", "411016", ["IMAX Laser", "Dolby Atmos", "Recliner Lounge"]),
        ("CINEFLIX Seasons Hadapsar", "Magarpatta City, Hadapsar, Pune", "411013", ["Dolby Atmos", "Food Court"]),
    ]),
]

FOOD_CATALOGUE = [
    ("Popcorn", "Salted Butter Tub (Large)", "Freshly popped golden corn with melted farm butter.", Decimal("280.00"), False, True),
    ("Popcorn", "Caramel Crunch Popcorn", "Artisanal caramelized popcorn with sea salt.", Decimal("320.00"), False, True),
    ("Combos", "Couple Blockbuster Combo", "1 Large Tub Popcorn + 2 Chilled Colas + Nachos.", Decimal("640.00"), True, True),
    ("Combos", "IMAX VIP Feast Combo", "2 Gourmet Burgers + 1 Caramel Popcorn + 2 Cold Coffees.", Decimal("890.00"), True, False),
    ("Snacks", "Loaded Cheese Nachos", "Crispy tortilla chips with warm jalapeno cheddar dip.", Decimal("290.00"), False, True),
    ("Snacks", "Peri-Peri Chicken Tenders", "Crispy spiced chicken strips with garlic aioli.", Decimal("340.00"), False, False),
    ("Beverages", "Iced Belgian Cold Coffee", "Rich espresso blended with Belgian chocolate.", Decimal("240.00"), False, True),
    ("Beverages", "Sparkling Mint Mojito", "Refreshing lime and mint cooler.", Decimal("190.00"), False, True),
]


class Command(BaseCommand):
    help = "Populate CINEFLIX MySQL database with realistic sample data for local demos."

    def handle(self, *args, **options):
        if Movie.objects.exists() and Theatre.objects.exists():
            self.stdout.write(self.style.WARNING("Database already seeded. Skipping duplicate seed."))
            return

        with transaction.atomic():
            customer_role, _ = Role.objects.get_or_create(name=Role.CUSTOMER)
            admin_role, _ = Role.objects.get_or_create(name=Role.ADMIN)

            SeatCategory.objects.get_or_create(
                name=SeatCategory.STANDARD,
                defaults={"display_name": "Standard", "base_multiplier": Decimal("1.00"), "color_hex": "#10B981", "display_order": 1},
            )
            SeatCategory.objects.get_or_create(
                name=SeatCategory.PREMIUM,
                defaults={"display_name": "Premium", "base_multiplier": Decimal("1.35"), "color_hex": "#3B82F6", "display_order": 2},
            )
            SeatCategory.objects.get_or_create(
                name=SeatCategory.RECLINER,
                defaults={"display_name": "Recliner VIP", "base_multiplier": Decimal("1.85"), "color_hex": "#F59E0B", "display_order": 3},
            )

            admin_user, created = User.objects.get_or_create(
                email="admin@cineflix.local",
                defaults={
                    "full_name": "CINEFLIX Operations Admin",
                    "role": admin_role,
                    "is_staff": True,
                    "is_superuser": True,
                },
            )
            if created:
                admin_user.set_password("Admin@12345")
                admin_user.save()

            customers = []
            sample_names = [
                ("aarav@cineflix.local", "Aarav Sharma", "+91-9810011223"),
                ("priya@cineflix.local", "Priya Nair", "+91-9820044556"),
                ("rohan@cineflix.local", "Rohan Deshmukh", "+91-9830077889"),
                ("ananya@cineflix.local", "Ananya Iyer", "+91-9840099001"),
                ("kabir@cineflix.local", "Kabir Mehta", "+91-9850022334"),
            ]
            for email, name, phone in sample_names:
                u, c = User.objects.get_or_create(
                    email=email,
                    defaults={"full_name": name, "role": customer_role},
                )
                if c:
                    u.set_password("Customer@123")
                    u.save()
                u.profile.phone = phone
                u.profile.save()
                customers.append(u)

            # Cities, Theatres, Screens & Seats
            all_screens = []
            all_theatres = []
            first_city = None
            for city_name, state, theatres_spec in CITIES_AND_THEATRES:
                city, _ = City.objects.get_or_create(
                    name=city_name, defaults={"state": state, "country": "India"}
                )
                if not first_city:
                    first_city = city
                for t_name, addr, pin, amenities in theatres_spec:
                    theatre, _ = Theatre.objects.get_or_create(
                        city=city,
                        name=t_name,
                        defaults={
                            "address": addr,
                            "pincode": pin,
                            "amenities": amenities,
                            "contact_phone": "+91-22-4000-9000",
                        },
                    )
                    all_theatres.append(theatre)
                    screen_configs = [
                        ("Audi 1 - IMAX", Screen.TYPE_IMAX, 8, 12, "IMAX 12-Channel"),
                        ("Audi 2 - Dolby", Screen.TYPE_DOLBY, 7, 10, "Dolby Atmos 64-Channel"),
                        ("Audi 3 - Classic", Screen.TYPE_2D, 6, 10, "Dolby Digital 7.1"),
                    ]
                    for s_name, s_type, rows, cols, sound in screen_configs:
                        screen, _ = Screen.objects.get_or_create(
                            theatre=theatre,
                            name=s_name,
                            defaults={
                                "screen_type": s_type,
                                "total_rows": rows,
                                "total_cols": cols,
                                "sound_system": sound,
                            },
                        )
                        generate_screen_layout(screen)
                        all_screens.append(screen)

            for c in customers:
                c.profile.preferred_city = first_city
                c.profile.save(update_fields=["preferred_city"])

            # Genres & Movies
            now_showing_movies = []
            for m_data in MOVIES_DATA:
                genres_names = m_data["genres"]
                movie, _ = Movie.objects.get_or_create(
                    title=m_data["title"],
                    defaults={
                        "tagline": m_data["tagline"],
                        "synopsis": m_data["synopsis"],
                        "runtime_mins": m_data["runtime_mins"],
                        "release_date": datetime.date.fromisoformat(m_data["release_date"]),
                        "language": m_data["language"],
                        "certification": m_data["certification"],
                        "director": m_data["director"],
                        "cast_list": m_data["cast_list"],
                        "poster_url": m_data["poster_url"],
                        "backdrop_url": m_data["backdrop_url"],
                        "trailer_url": m_data["trailer_url"],
                        "rating_avg": Decimal(str(m_data["rating_avg"])),
                        "rating_count": random.randint(180, 1400),
                        "popularity_score": m_data["popularity_score"],
                        "status": m_data["status"],
                        "is_featured": m_data["is_featured"],
                    },
                )
                for g_name in genres_names:
                    genre_obj, _ = Genre.objects.get_or_create(name=g_name)
                    MovieGenre.objects.get_or_create(movie=movie, genre=genre_obj)
                if movie.status == Movie.NOW_SHOWING:
                    now_showing_movies.append(movie)

            # Pricing Rules
            PricingRule.objects.get_or_create(
                name="Evening Prime Time Surge",
                rule_type=PricingRule.PEAK_HOUR,
                defaults={
                    "multiplier": Decimal("1.150"),
                    "priority": 10,
                    "conditions": {"start_hour": 18, "end_hour": 23},
                },
            )
            PricingRule.objects.get_or_create(
                name="Weekend Blockbuster Multiplier",
                rule_type=PricingRule.WEEKEND,
                defaults={
                    "multiplier": Decimal("1.100"),
                    "priority": 20,
                    "conditions": {"days": [4, 5, 6]},
                },
            )
            PricingRule.objects.get_or_create(
                name="High Occupancy Dynamic Surge",
                rule_type=PricingRule.OCCUPANCY,
                defaults={
                    "multiplier": Decimal("1.200"),
                    "priority": 30,
                    "conditions": {"min_occupancy": 0.65, "max_occupancy": 1.01},
                },
            )
            PricingRule.objects.get_or_create(
                name="IMAX Laser Format Premium",
                rule_type=PricingRule.SCREEN_TYPE,
                defaults={
                    "screen_type": "IMAX",
                    "multiplier": Decimal("1.250"),
                    "priority": 5,
                },
            )

            # Food Categories & Theatre-wise Stock
            cat_map = {}
            for idx, cname in enumerate(["Popcorn", "Combos", "Snacks", "Beverages"], start=1):
                cat_obj, _ = FoodCategory.objects.get_or_create(
                    name=cname, defaults={"display_order": idx}
                )
                cat_map[cname] = cat_obj

            food_by_theatre = {}
            for theatre in all_theatres:
                food_by_theatre[theatre.id] = []
                for cname, fname, fdesc, fprice, is_combo, is_veg in FOOD_CATALOGUE:
                    fi, _ = FoodItem.objects.get_or_create(
                        theatre=theatre,
                        name=fname,
                        defaults={
                            "category": cat_map[cname],
                            "description": fdesc,
                            "price": fprice,
                            "is_combo": is_combo,
                            "is_veg": is_veg,
                            "stock_qty": random.randint(25, 80),
                            "low_stock_threshold": 12,
                        },
                    )
                    food_by_theatre[theatre.id].append(fi)

            # Schedule Shows across next 7 days on all screens
            base_now = timezone.localtime(timezone.now()).replace(minute=0, second=0, microsecond=0)
            show_slots = [10, 14, 18, 21]
            created_shows = []
            for day_offset in range(0, 7):
                target_day = base_now + datetime.timedelta(days=day_offset)
                for s_idx, screen in enumerate(all_screens):
                    # Schedule 2 shows per day per screen to keep seed fast & clean
                    for slot_idx in (0, 2) if s_idx % 2 == 0 else (1, 3):
                        hour = show_slots[slot_idx]
                        start_dt = target_day.replace(hour=hour)
                        if start_dt <= timezone.now() + datetime.timedelta(minutes=30):
                            continue
                        movie = now_showing_movies[(s_idx + day_offset + slot_idx) % len(now_showing_movies)]
                        end_dt = start_dt + datetime.timedelta(minutes=movie.runtime_mins + 20)
                        base_price = (
                            Decimal("320.00")
                            if screen.screen_type == Screen.TYPE_IMAX
                            else Decimal("240.00")
                        )
                        show = Show.objects.create(
                            movie=movie,
                            screen=screen,
                            start_time=start_dt,
                            end_time=end_dt,
                            base_price=base_price,
                            language=movie.language,
                            format=screen.screen_type if screen.screen_type != Screen.TYPE_DOLBY else "2D",
                        )
                        materialize_show_seats(show)
                        created_shows.append(show)

            # Generate sample realistic bookings, payments, F&B orders, reviews, watchlists
            methods = ["UPI", "CARD", "WALLET"]
            for i in range(min(18, len(created_shows))):
                show = created_shows[i]
                customer = customers[i % len(customers)]
                avail_seats = list(
                    ShowSeat.objects.filter(show=show, status=ShowSeat.AVAILABLE)
                    .order_by("id")[: random.choice([2, 3])]
                )
                if not avail_seats:
                    continue
                hold = SeatReservationEngine.create_hold(
                    user=customer,
                    show_id=show.id,
                    show_seat_ids=[ss.id for ss in avail_seats],
                )
                t_foods = food_by_theatre.get(show.screen.theatre_id, [])
                food_req = (
                    [{"food_item_id": t_foods[i % len(t_foods)].id, "quantity": 1}]
                    if t_foods and i % 2 == 0
                    else []
                )
                booking = BookingService.create_pending_booking(
                    user=customer,
                    hold_token=str(hold.hold_token),
                    idempotency_key=f"seed-booking-{uuid.uuid4()}",
                    food_items=food_req,
                )
                if i % 6 == 5:
                    # Simulate a failed payment attempt followed by a retry success or cancellation
                    SimulatedPaymentService.process_payment(
                        user=customer,
                        booking_id=booking.id,
                        method=methods[i % 3],
                        idempotency_key=f"seed-fail-{uuid.uuid4()}",
                        simulate_outcome="INSUFFICIENT_FUNDS",
                    )
                    SimulatedPaymentService.process_payment(
                        user=customer,
                        booking_id=booking.id,
                        method="UPI",
                        idempotency_key=f"seed-retry-{uuid.uuid4()}",
                        simulate_outcome="SUCCESS",
                    )
                    BookingService.cancel_booking(customer, booking.id, reason="Plan changed")
                else:
                    SimulatedPaymentService.process_payment(
                        user=customer,
                        booking_id=booking.id,
                        method=methods[i % 3],
                        idempotency_key=f"seed-pay-{uuid.uuid4()}",
                        simulate_outcome="SUCCESS",
                    )

            # Reviews & Watchlists
            for idx, customer in enumerate(customers):
                m = now_showing_movies[idx % len(now_showing_movies)]
                Review.objects.get_or_create(
                    user=customer,
                    movie=m,
                    defaults={
                        "rating": 9,
                        "title": "Stunning theatrical experience!",
                        "comment": "Incredible sound design and razor-sharp visuals on the big screen.",
                        "is_verified_booking": True,
                    },
                )
                Watchlist.objects.get_or_create(
                    user=customer,
                    movie=now_showing_movies[(idx + 2) % len(now_showing_movies)],
                )

            log_admin_action(
                actor=admin_user,
                action="SYSTEM_SEEDED",
                entity_type="Platform",
                entity_id="CINEFLIX",
                after_state={
                    "theatres": len(all_theatres),
                    "screens": len(all_screens),
                    "movies": len(MOVIES_DATA),
                    "shows": len(created_shows),
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded CINEFLIX: {len(all_theatres)} theatres, {len(all_screens)} screens, "
                f"{len(MOVIES_DATA)} movies, {len(created_shows)} shows."
            )
        )
