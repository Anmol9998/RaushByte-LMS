from django.conf import settings
from django.db import models


class Certificate(models.Model):
    STATUS_PENDING = "pending"
    STATUS_GENERATED = "generated"
    STATUS_APPROVED = "approved"
    STATUS_REJECTED = "rejected"
    STATUS_ISSUED = "issued"

    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_GENERATED, "Generated"),
        (STATUS_APPROVED, "Approved"),
        (STATUS_REJECTED, "Rejected"),
        (STATUS_ISSUED, "Issued"),
    ]

    enrollment = models.OneToOneField(
        "enrollments.Enrollment",
        on_delete=models.CASCADE,
        related_name="certificate",
    )
    certificate_number = models.CharField(max_length=50, unique=True)
    student_name = models.CharField(max_length=255)
    course_name = models.CharField(max_length=255)
    start_date = models.DateField()
    end_date = models.DateField()
    issue_date = models.DateField(auto_now_add=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
    )

    # Stores the mentor's reason when a certificate is rejected.
    rejection_reason = models.TextField(
        blank=True,
        default="",
    )

    generated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="generated_certificates",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_certificates",
    )

    pdf_file = models.FileField(
        upload_to="certificates/",
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.certificate_number} - {self.student_name}"
