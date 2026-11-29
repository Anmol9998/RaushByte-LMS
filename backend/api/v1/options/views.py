from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from quizzes.models import Option
from .serializers import OptionSerializer
from .permissions import IsAdminRole


def is_admin(user):
    return bool(
        user.is_staff or user.is_superuser or getattr(user, "role", "") == "admin"
    )


class OptionListCreateView(generics.ListCreateAPIView):
    serializer_class = OptionSerializer

    def get_queryset(self):
        queryset = Option.objects.select_related(
            "question",
            "question__quiz",
            "question__quiz__module",
            "question__quiz__module__course",
        ).order_by("order")

        if not is_admin(self.request.user):
            queryset = queryset.filter(
                is_active=True,
                question__is_active=True,
                question__quiz__is_active=True,
                question__quiz__status="published",
                question__quiz__module__is_active=True,
                question__quiz__module__course__is_active=True,
            )

        question_id = self.request.query_params.get("question_id")
        if question_id:
            queryset = queryset.filter(question_id=question_id)

        return queryset

    def get_serializer(self, *args, **kwargs):
        serializer = super().get_serializer(*args, **kwargs)

        if not is_admin(self.request.user):
            target_serializer = (
                serializer.child if hasattr(serializer, "child") else serializer
            )
            target_serializer.fields.pop("is_correct", None)

        return serializer

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAdminRole()]


class OptionDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = OptionSerializer

    def get_queryset(self):
        queryset = Option.objects.select_related(
            "question",
            "question__quiz",
            "question__quiz__module",
            "question__quiz__module__course",
        )

        if not is_admin(self.request.user):
            queryset = queryset.filter(
                is_active=True,
                question__is_active=True,
                question__quiz__is_active=True,
                question__quiz__status="published",
                question__quiz__module__is_active=True,
                question__quiz__module__course__is_active=True,
            )

        return queryset

    def get_serializer(self, *args, **kwargs):
        serializer = super().get_serializer(*args, **kwargs)

        if not is_admin(self.request.user):
            target_serializer = (
                serializer.child if hasattr(serializer, "child") else serializer
            )
            target_serializer.fields.pop("is_correct", None)

        return serializer

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAdminRole()]
