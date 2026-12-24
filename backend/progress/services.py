from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction
from django.utils import timezone

from assignments.models import Assignment
from courses.models import Lesson
from progress.models import (
    Progress,
    LessonCompletion,
    AssignmentCompletion,
    QuizCompletion,
)
from quizzes.models import Quiz

ZERO = Decimal("0.00")
HUNDRED = Decimal("100.00")


def get_course_totals(course):
    total_lessons = Lesson.objects.filter(
        module__course=course,
        is_active=True,
    ).count()

    total_assignments = Assignment.objects.filter(
        course=course,
        is_deleted=False,
    ).count()

    total_quizzes = Quiz.objects.filter(
        module__course=course,
        is_active=True,
    ).count()

    return {
        "lessons": total_lessons,
        "assignments": total_assignments,
        "quizzes": total_quizzes,
        "total": total_lessons + total_assignments + total_quizzes,
    }


def get_completed_counts(progress):
    return {
        "lessons": progress.completed_lessons,
        "assignments": progress.completed_assignments,
        "quizzes": progress.completed_quizzes,
        "total": (
            progress.completed_lessons
            + progress.completed_assignments
            + progress.completed_quizzes
        ),
    }


def calculate_progress_percentage(progress):
    totals = get_course_totals(progress.enrollment.course)
    completed = get_completed_counts(progress)["total"]
    total = totals["total"]

    if total == 0:
        return ZERO

    percentage = (Decimal(completed) * Decimal("100") / Decimal(total)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )

    return min(percentage, HUNDRED)


@transaction.atomic
def recalculate_progress(progress):
    enrollment = progress.enrollment

    progress.completed_lessons = LessonCompletion.objects.filter(
        enrollment=enrollment,
        is_active=True,
    ).count()

    progress.completed_assignments = AssignmentCompletion.objects.filter(
        enrollment=enrollment,
        is_active=True,
    ).count()

    progress.completed_quizzes = QuizCompletion.objects.filter(
        enrollment=enrollment,
        is_active=True,
    ).count()

    progress.progress_percentage = calculate_progress_percentage(progress)

    if progress.progress_percentage >= HUNDRED:
        if progress.completed_at is None:
            progress.completed_at = timezone.now()

        if enrollment.status != "completed":
            enrollment.status = "completed"
            if enrollment.completed_at is None:
                enrollment.completed_at = timezone.now()

            enrollment.save(update_fields=["status", "completed_at"])
    else:
        progress.completed_at = None

        if enrollment.status == "completed":
            enrollment.status = "in_progress"
            enrollment.completed_at = None
            enrollment.save(update_fields=["status", "completed_at"])

    progress.save(
        update_fields=[
            "completed_lessons",
            "completed_assignments",
            "completed_quizzes",
            "progress_percentage",
            "completed_at",
            "last_accessed",
        ]
    )

    return progress


@transaction.atomic
def increment_progress(progress, field_name, amount=1):
    if field_name not in {
        "completed_lessons",
        "completed_assignments",
        "completed_quizzes",
    }:
        raise ValueError(f"Invalid progress field: {field_name}")

    return recalculate_progress(progress)


def reset_progress(progress):
    progress.completed_lessons = 0
    progress.completed_assignments = 0
    progress.completed_quizzes = 0
    progress.progress_percentage = ZERO
    progress.completed_at = None

    progress.save(
        update_fields=[
            "completed_lessons",
            "completed_assignments",
            "completed_quizzes",
            "progress_percentage",
            "completed_at",
        ]
    )

    return progress


def get_or_create_progress(enrollment):
    progress, _ = Progress.objects.get_or_create(enrollment=enrollment)
    return progress
