from django.db import models
from django.conf import settings
from django.utils import timezone


User = settings.AUTH_USER_MODEL


class TimeStampedSoftDeleteModel(models.Model):
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_deleted", "deleted_at", "updated_at"])

    def delete(self, *args, **kwargs):
        self.soft_delete()


class Assignment(TimeStampedSoftDeleteModel):
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("published", "Published"),
        ("closed", "Closed"),
        ("archived", "Archived"),
    ]
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    course = models.ForeignKey(
        "courses.Course", on_delete=models.CASCADE, related_name="mentor_created_assignments",
        null=True, blank=True,
    )
    module_id = models.CharField(max_length=100, blank=True)
    total_marks = models.IntegerField(default=100)
    passing_marks = models.IntegerField(default=50)
    due_date = models.DateTimeField(null=True, blank=True)
    allow_resubmission = models.BooleanField(default=True)
    max_attempts = models.IntegerField(default=1)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")


class AssignmentSubmission(TimeStampedSoftDeleteModel):
    STATUS_CHOICES = [
        ("submitted", "Submitted"),
        ("graded", "Graded"),
        ("resubmission_requested", "Resubmission Requested"),
        ("finalized", "Finalized"),
    ]

    assignment = models.ForeignKey(
        Assignment, on_delete=models.CASCADE, related_name="submissions",
    )
    student = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="assignment_submissions",
        limit_choices_to={"role": "student"},
    )
    file_url = models.URLField(max_length=500, blank=True)
