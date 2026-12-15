from django.contrib import admin
from .models import Seat, SeatCategory, SeatHold

admin.site.register(SeatCategory)
admin.site.register(Seat)
admin.site.register(SeatHold)
