from django.contrib import admin
from .models import Certificate


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = (
        "certificate_number",
        "student_name",
        "course_name",
        "status",
        "issue_date",
    )
    list_filter = ("status", "issue_date")
    search_fields = ("certificate_number", "student_name", "course_name")