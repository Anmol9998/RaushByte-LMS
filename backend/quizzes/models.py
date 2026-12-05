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


class Quiz(TimeStampedSoftDeleteModel):
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("published", "Published"),
        ("unpublished", "Unpublished"),
        ("archived", "Archived"),
    ]
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    course = models.ForeignKey(
        "courses.Course", on_delete=models.CASCADE, related_name="mentor_quizzes",
        null=True, blank=True,
    )
    module_id = models.CharField(max_length=100, blank=True)

    batch = models.ForeignKey(
        "internship_batches.InternshipBatch", on_delete=models.CASCADE,
        related_name="quizzes", null=True, blank=True,
    )
    due_date = models.DateTimeField(null=True, blank=True)
    time_limit_minutes = models.PositiveIntegerField(null=True, blank=True)
    total_marks = models.PositiveIntegerField(default=0)
    passing_marks = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")
    created_by = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="created_quizzes",
        limit_choices_to={"role": "mentor"},
    )
    class Meta:
        db_table = "quizzes"
        ordering = ["-created_at"]
        verbose_name = "Quiz"
        verbose_name_plural = "Quizzes"
    def __str__(self):
        return self.title


class QuizQuestion(TimeStampedSoftDeleteModel):
    QUESTION_TYPE_CHOICES = [
        ("mcq", "Multiple Choice"),
        ("true_false", "True / False"),
        ("short_answer", "Short Answer"),
    ]
    quiz = models.ForeignKey(
        Quiz, on_delete=models.CASCADE, related_name="questions",
    )
    question_type = models.CharField(
        max_length=20, choices=QUESTION_TYPE_CHOICES, default="mcq",
    )
    text = models.TextField()
    options = models.JSONField(default=list, blank=True)
    correct_answer = models.TextField(blank=True)
    marks = models.PositiveIntegerField(default=1)
    order = models.PositiveIntegerField(default=0)
    class Meta:
        db_table = "quiz_questions"
        ordering = ["order", "id"]
        verbose_name = "Quiz Question"
        verbose_name_plural = "Quiz Questions"
    def __str__(self):
        return self.text[:50]


class QuizAttempt(TimeStampedSoftDeleteModel):
    STATUS_CHOICES = [
        ("in_progress", "In Progress"),
        ("submitted", "Submitted"),
        ("graded", "Graded"),
    ]

    quiz = models.ForeignKey(
        Quiz, on_delete=models.CASCADE, related_name="attempts",
    )
    student = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="quiz_attempts",
        limit_choices_to={"role": "student"},
    )
    answers = models.JSONField(default=dict, blank=True)

    score = models.PositiveIntegerField(null=True, blank=True)
    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="in_progress")
    class Meta:
        db_table = "quiz_attempts"
        ordering = ["-started_at"]
        verbose_name = "Quiz Attempt"
        verbose_name_plural = "Quiz Attempts"
    def __str__(self):
        return f"{self.student.get_full_name() or self.student.username} - {self.quiz.title}"
