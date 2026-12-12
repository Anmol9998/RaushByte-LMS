from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from quizzes.models import QuizResult

from .serializers import QuizResultSerializer
from .permissions import IsAdminRole


def is_admin(user):
    return bool(
        user.is_staff or user.is_superuser or getattr(user, "role", "") == "admin"
    )


class QuizResultListCreateView(generics.ListAPIView):
    serializer_class = QuizResultSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = QuizResult.objects.select_related(
            "quiz_attempt",
            "quiz_attempt__student",
            "quiz_attempt__quiz",
        ).order_by("-completed_at")

        user = self.request.user

        # Students can only access their own results.
        if not is_admin(user):
            queryset = queryset.filter(quiz_attempt__student=user)

        quiz_attempt_id = self.request.query_params.get("quiz_attempt_id")

        if quiz_attempt_id:
            queryset = queryset.filter(quiz_attempt_id=quiz_attempt_id)

        return queryset


class QuizResultDetailView(generics.RetrieveAPIView):
    serializer_class = QuizResultSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = QuizResult.objects.select_related(
            "quiz_attempt",
            "quiz_attempt__student",
            "quiz_attempt__quiz",
        )

        user = self.request.user

        if not is_admin(user):
            queryset = queryset.filter(quiz_attempt__student=user)

        return queryset
