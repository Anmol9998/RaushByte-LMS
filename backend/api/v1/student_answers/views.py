from django.shortcuts import get_object_or_404

from rest_framework import generics
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated

from quizzes.models import StudentAnswer, QuizAttempt
from .serializers import StudentAnswerSerializer
from .permissions import IsAdminRole


def is_admin(user):
    return bool(
        user.is_staff or user.is_superuser or getattr(user, "role", "") == "admin"
    )


class StudentAnswerListCreateView(generics.ListCreateAPIView):
    serializer_class = StudentAnswerSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = StudentAnswer.objects.select_related(
            "quiz_attempt",
            "question",
        ).order_by("answered_at")

        user = self.request.user

        if not is_admin(user):
            queryset = queryset.filter(quiz_attempt__student=user)

        quiz_attempt_id = self.request.query_params.get("quiz_attempt_id")
        question_id = self.request.query_params.get("question_id")

        if quiz_attempt_id:
            queryset = queryset.filter(quiz_attempt_id=quiz_attempt_id)

        if question_id:
            queryset = queryset.filter(question_id=question_id)

        return queryset

    def perform_create(self, serializer):
        user = self.request.user

        if is_admin(user):
            serializer.save()
            return

        attempt = serializer.validated_data["quiz_attempt"]

        if attempt.student_id != user.id:
            raise PermissionDenied(
                "You cannot submit answers for another student's attempt."
            )

        if attempt.status != "in_progress":
            raise ValidationError(
                "Answers can only be saved for an in-progress attempt."
            )

        serializer.save()


class StudentAnswerDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = StudentAnswerSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = StudentAnswer.objects.select_related(
            "quiz_attempt",
            "question",
        )

        if is_admin(self.request.user):
            return queryset

        return queryset.filter(quiz_attempt__student=self.request.user)

    def perform_update(self, serializer):
        user = self.request.user
        instance = self.get_object()

        if not is_admin(user):
            if instance.quiz_attempt.status != "in_progress":
                raise ValidationError("Submitted quiz answers cannot be changed.")

            attempt = serializer.validated_data.get(
                "quiz_attempt",
                instance.quiz_attempt,
            )

            if attempt.student_id != user.id:
                raise PermissionDenied(
                    "You cannot move an answer to another student's attempt."
                )

        serializer.save()

    def perform_destroy(self, instance):
        user = self.request.user

        if not is_admin(user):
            if instance.quiz_attempt.status != "in_progress":
                raise ValidationError("Submitted quiz answers cannot be deleted.")

        instance.delete()
