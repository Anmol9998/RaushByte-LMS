from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema

from api.v1.quiz_completions.serializers import QuizCompletionErrorSerializer
from api.v1.quiz_attempts.permissions import IsAdminRole


class QuizCompletionView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

    @extend_schema(
        operation_id="quiz_completion_create",
        summary="Create quiz completion",
        description=(
            "Manual quiz completion is not supported. "
            "Quiz completion is recorded automatically when a quiz attempt is submitted."
        ),
        request=None,
        responses={
            403: QuizCompletionErrorSerializer,
        },
        tags=["Quiz Completions"],
    )
    def post(self, request):
        return Response(
            {
                "detail": (
                    "Quiz completion is recorded automatically "
                    "when a quiz attempt is submitted."
                )
            },
            status=status.HTTP_403_FORBIDDEN,
        )