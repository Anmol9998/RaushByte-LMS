from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from quizzes.models import Quiz
from .serializers import QuizSerializer
from .permissions import IsAdminRole


def is_admin(user):
    return bool(
        user.is_staff or user.is_superuser or getattr(user, "role", "") == "admin"
    )


class QuizListCreateView(generics.ListCreateAPIView):
    serializer_class = QuizSerializer

    def get_queryset(self):
        queryset = Quiz.objects.select_related(
            "module",
            "module__course",
        ).order_by("-created_at")

        user = self.request.user

        if not is_admin(user):
            queryset = queryset.filter(
                is_active=True,
                status="published",
                module__is_active=True,
                module__course__is_active=True,
            )

        module_id = self.request.query_params.get("module_id")
        if module_id:
            queryset = queryset.filter(module_id=module_id)

        status_filter = self.request.query_params.get("status")

        # Only admins can filter for draft or closed quizzes.
        if status_filter and is_admin(user):
            queryset = queryset.filter(status=status_filter)

        return queryset

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAdminRole()]


class QuizDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = QuizSerializer

    def get_queryset(self):
        queryset = Quiz.objects.select_related(
            "module",
            "module__course",
        )

        if not is_admin(self.request.user):
            queryset = queryset.filter(
                is_active=True,
                status="published",
                module__is_active=True,
                module__course__is_active=True,
            )

        return queryset

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAdminRole()]
