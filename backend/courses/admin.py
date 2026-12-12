<<<<<<< HEAD
from django.contrib import admin
=======

from django.contrib import admin
from enrollments.models import Enrollment


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("student", "course", "enrolled_at", "is_active")
    list_filter = ("is_active", "enrolled_at")
    search_fields = ("student__username", "course__title")
>>>>>>> 7da22ce (Add certificate generation module and APIs)
