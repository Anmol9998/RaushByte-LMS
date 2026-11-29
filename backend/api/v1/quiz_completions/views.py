from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.v1.quiz_attempts.permissions import IsAdminRole


class QuizCompletionView(APIView):
    permission_classes = [IsAuthenticated, IsAdminRole]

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
