from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes


from enrollments.models import Enrollment
from progress.services import (
    get_or_create_progress,
    increment_progress,
)
from quizzes.models import (
    QuizAttempt,
    StudentAnswer,
    QuizResult,
)

from .permissions import IsAdminRole
from .serializers import (
    QuizAttemptSerializer,
    SubmitQuizResponseSerializer,
    ErrorResponseSerializer,
)

class QuizAttemptListCreateView(generics.ListCreateAPIView):
    serializer_class = QuizAttemptSerializer

    def get_queryset(self):
        queryset = (
            QuizAttempt.objects.select_related(
                "student",
                "quiz",
            )
            .all()
            .order_by("-started_at")
        )

        # Students can only see their own attempts.
        if not (
            self.request.user.is_staff
            or self.request.user.is_superuser
            or getattr(self.request.user, "role", None) == "admin"
        ):
            queryset = queryset.filter(student=self.request.user)

        quiz_id = self.request.query_params.get("quiz_id")

        if quiz_id:
            queryset = queryset.filter(quiz_id=quiz_id)

        return queryset

    def get_permissions(self):
        if self.request.method in ["GET", "POST"]:
            return [IsAuthenticated()]
        return [IsAdminRole()]

    def perform_create(self, serializer):
        serializer.save(student=self.request.user)


class QuizAttemptDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = QuizAttempt.objects.select_related(
        "student",
        "quiz",
    ).all()

    serializer_class = QuizAttemptSerializer

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAdminRole()]



class SubmitQuizView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="submit_quiz_attempt",
        summary="Submit a quiz attempt",
        description=(
            "Grades the student's answers, calculates the quiz result, "
            "updates the attempt status, and increments course progress."
        ),
        parameters=[
            OpenApiParameter(
                name="pk",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.PATH,
                description="Unique quiz attempt ID.",
            )
        ],
        request=None,
        responses={
            200: SubmitQuizResponseSerializer,
            400: ErrorResponseSerializer,
            403: ErrorResponseSerializer,
            404: ErrorResponseSerializer,
        },
        tags=["Quiz Attempts"],
    )
    @transaction.atomic
    def post(self, request, pk):
        attempt = get_object_or_404(
            QuizAttempt.objects.select_related(
                "student",
                "quiz",
                "quiz__module",
                "quiz__module__course",
            ),
            pk=pk,
        )

        # Students can only submit their own attempts.
        if (
            attempt.student != request.user
            and not request.user.is_staff
            and not request.user.is_superuser
            and getattr(request.user, "role", None) != "admin"
        ):
            return Response(
                {"detail": "You cannot submit another student's attempt."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if attempt.status == "submitted":
            return Response(
                {"detail": "This quiz has already been submitted."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        answers = StudentAnswer.objects.filter(
            quiz_attempt=attempt
        ).select_related("question")

        total_questions = attempt.quiz.questions.count()

        if total_questions == 0:
            return Response(
                {"detail": "No questions found for this quiz."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        correct_answers = 0
        obtained_marks = 0

        # Grade every submitted answer.
        for answer in answers:
            selected_ids = set(
                answer.selected_options.values_list("id", flat=True)
            )

            correct_ids = set(
                answer.question.options.filter(
                    is_correct=True,
                    is_active=True,
                ).values_list("id", flat=True)
            )

            is_correct = bool(correct_ids) and selected_ids == correct_ids

            answer.is_correct = is_correct
            answer.marks_obtained = (
                answer.question.marks if is_correct else 0
            )

            answer.save(
                update_fields=["is_correct", "marks_obtained"]
            )

            if is_correct:
                correct_answers += 1
                obtained_marks += answer.question.marks

        # Calculate the final result after grading every answer.
        wrong_answers = total_questions - correct_answers

        total_marks = sum(
            question.marks
            for question in attempt.quiz.questions.all()
        )

        percentage = (
            (obtained_marks / total_marks) * 100
            if total_marks > 0
            else 0
        )

        status_result = "passed" if percentage >= 40 else "failed"

        # Mark the attempt as submitted.
        attempt.status = "submitted"
        attempt.score = obtained_marks
        attempt.submitted_at = timezone.now()
        attempt.save()

        result, created = QuizResult.objects.update_or_create(
            quiz_attempt=attempt,
            defaults={
                "total_questions": total_questions,
                "correct_answers": correct_answers,
                "wrong_answers": wrong_answers,
                "total_marks": total_marks,
                "obtained_marks": obtained_marks,
                "percentage": percentage,
                "status": status_result,
            },
        )

        enrollment = get_object_or_404(
            Enrollment,
            student=attempt.student,
            course=attempt.quiz.module.course,
        )

        progress = get_or_create_progress(enrollment)

        if created:
            increment_progress(
                progress,
                "completed_quizzes",
            )

        response_data = {
            "message": "Quiz submitted successfully.",
            "quiz_attempt": str(attempt.id),
            "result_id": str(result.id),
            "student": (
                attempt.student.get_full_name()
                or attempt.student.username
            ),
            "course": attempt.quiz.module.course.title,
            "quiz": attempt.quiz.title,
            "total_questions": total_questions,
            "correct_answers": correct_answers,
            "wrong_answers": wrong_answers,
            "total_marks": total_marks,
            "obtained_marks": obtained_marks,
            "percentage": percentage,
            "status": status_result,
        }

        return Response(
            response_data,
            status=status.HTTP_200_OK,
        )
