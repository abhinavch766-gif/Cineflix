from django.contrib import admin
from .models import Role, User, UserProfile

admin.site.register(Role)
admin.site.register(User)
admin.site.register(UserProfile)
