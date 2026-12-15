from django.db import models
from django.utils.text import slugify


class City(models.Model):
    name = models.CharField(max_length=100, unique=True)
    state = models.CharField(max_length=100)
    country = models.CharField(max_length=80, default="India")
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "cities"
        verbose_name_plural = "Cities"
        ordering = ["name"]

    def __str__(self):
        return f"{self.name}, {self.state}"


class Theatre(models.Model):
    city = models.ForeignKey(City, on_delete=models.PROTECT, related_name="theatres")
    name = models.CharField(max_length=200, db_index=True)
    slug = models.SlugField(max_length=240, unique=True, blank=True)
    address = models.TextField()
    pincode = models.CharField(max_length=16, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    amenities = models.JSONField(default=list, blank=True)
    contact_phone = models.CharField(max_length=24, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "theatres"
        ordering = ["city__name", "name"]
        indexes = [
            models.Index(fields=["city", "is_active"], name="idx_theatre_city_active"),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(f"{self.name}-{self.city.name}")[:220] or "theatre"
            candidate = base
            idx = 1
            while Theatre.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
                candidate = f"{base}-{idx}"
                idx += 1
            self.slug = candidate
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.city.name})"


class Screen(models.Model):
    TYPE_2D = "2D"
    TYPE_3D = "3D"
    TYPE_IMAX = "IMAX"
    TYPE_DOLBY = "DOLBY"
    TYPE_4DX = "4DX"
    SCREEN_TYPE_CHOICES = [
        (TYPE_2D, "2D Digital"),
        (TYPE_3D, "3D Digital"),
        (TYPE_IMAX, "IMAX Laser"),
        (TYPE_DOLBY, "Dolby Atmos"),
        (TYPE_4DX, "4DX Motion"),
    ]

    theatre = models.ForeignKey(Theatre, on_delete=models.CASCADE, related_name="screens")
    name = models.CharField(max_length=80)
    screen_type = models.CharField(max_length=16, choices=SCREEN_TYPE_CHOICES, default=TYPE_2D)
    total_rows = models.PositiveSmallIntegerField(default=8)
    total_cols = models.PositiveSmallIntegerField(default=12)
    seat_capacity = models.PositiveIntegerField(default=0)
    sound_system = models.CharField(max_length=80, default="Dolby Digital 7.1")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "screens"
        ordering = ["theatre_id", "name"]
        constraints = [
            models.UniqueConstraint(fields=["theatre", "name"], name="uq_theatre_screen_name"),
        ]

    def __str__(self):
        return f"{self.theatre.name} - {self.name} ({self.screen_type})"
