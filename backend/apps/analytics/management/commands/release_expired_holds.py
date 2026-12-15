from django.core.management.base import BaseCommand

from apps.seating.services import SeatReservationEngine


class Command(BaseCommand):
    help = "Release all expired seat holds and mark them EXPIRED."

    def handle(self, *args, **options):
        released = SeatReservationEngine.release_expired_holds()
        self.stdout.write(
            self.style.SUCCESS(f"Released {released} expired held show seats.")
        )
