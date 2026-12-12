from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from quizzes.models import Question
from .serializers import QuestionSerializer
from .permissions import IsAdminRole


def is_admin(user):
    return bool(
        user.is_staff or user.is_superuser or getattr(user, "role", "") == "admin"
    )


class QuestionListCreateView(generics.ListCreateAPIView):
    serializer_class = QuestionSerializer

    def get_queryset(self):
        queryset = Question.objects.select_related(
            "quiz",
            "quiz__module",
            "quiz__module__course",
        ).order_by("order")

        if not is_admin(self.request.user):
            queryset = queryset.filter(
                is_active=True,
                quiz__is_active=True,
                quiz__status="published",
                quiz__module__is_active=True,
                quiz__module__course__is_active=True,
            )

        quiz_id = self.request.query_params.get("quiz_id")
        if quiz_id:
            queryset = queryset.filter(quiz_id=quiz_id)

        return queryset

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAdminRole()]


class QuestionDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = QuestionSerializer

    def get_queryset(self):
        queryset = Question.objects.select_related(
            "quiz",
            "quiz__module",
            "quiz__module__course",
        )

        if not is_admin(self.request.user):
            queryset = queryset.filter(
                is_active=True,
                quiz__is_active=True,
                quiz__status="published",
                quiz__module__is_active=True,
                quiz__module__course__is_active=True,
            )

        return queryset

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAdminRole()]
