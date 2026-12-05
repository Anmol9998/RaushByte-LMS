from django.db import models
from django.conf import settings


User = settings.AUTH_USER_MODEL


class TimeStampedSoftDeleteModel(models.Model):
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class StudentProgress(TimeStampedSoftDeleteModel):
    student = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="progress_records",
        limit_choices_to={"role": "student"},
    )

    course = models.ForeignKey(
        "courses.Course", on_delete=models.CASCADE, related_name="progress_records",
        null=True, blank=True,
    )
    batch = models.ForeignKey(
        "internship_batches.InternshipBatch", on_delete=models.CASCADE,
        related_name="progress_records", null=True, blank=True,
    )
    completion_percentage = models.PositiveIntegerField(default=0)

    completed_modules = models.PositiveIntegerField(default=0)
    total_modules = models.PositiveIntegerField(default=0)
    completed_lessons = models.PositiveIntegerField(default=0)
    total_lessons = models.PositiveIntegerField(default=0)
    average_quiz_score = models.PositiveIntegerField(null=True, blank=True)
    assignment_average = models.PositiveIntegerField(null=True, blank=True)
    attendance_percentage = models.PositiveIntegerField(null=True, blank=True)
    class Meta:
        db_table = "student_progress"
        unique_together = [("student", "course", "batch")]
        ordering = ["-updated_at"]
        verbose_name = "Student Progress"
        verbose_name_plural = "Student Progress Records"
    def __str__(self):
        return f"{self.student.get_full_name() or self.student.username} - {self.completion_percentage}%"
