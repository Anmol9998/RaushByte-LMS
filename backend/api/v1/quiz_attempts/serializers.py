from rest_framework import serializers
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field

from quizzes.models import QuizAttempt, Quiz


class QuizAttemptSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()

    student = serializers.PrimaryKeyRelatedField(
        read_only=True,
    )

    quiz = serializers.PrimaryKeyRelatedField(
        queryset=Quiz.objects.all(),
    )

    class Meta:
        model = QuizAttempt
        fields = [
            "id",
            "student",
            "quiz",
            "status",
            "started_at",
            "submitted_at",
            "score",
        ]

        read_only_fields = [
            "id",
            "student",
            "status",
            "started_at",
            "submitted_at",
            "score",
        ]

    @extend_schema_field(OpenApiTypes.STR)
    def get_id(self, obj):
        return str(obj.id)

    def validate(self, attrs):
        if self.instance:

            if "quiz" in attrs and attrs["quiz"] != self.instance.quiz:
                raise serializers.ValidationError(
                    {"quiz": "The quiz of an existing attempt cannot be changed."}
                )

        return attrs

    def to_representation(self, instance):
        data = super().to_representation(instance)

        data["student"] = {
            "id": str(instance.student.id),
            "name": (instance.student.get_full_name() or instance.student.username),
        }

        data["quiz"] = {
            "id": str(instance.quiz.id),
            "title": instance.quiz.title,
        }

        return data



class SubmitQuizResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    quiz_attempt = serializers.CharField()
    result_id = serializers.CharField()
    student = serializers.CharField()
    course = serializers.CharField()
    quiz = serializers.CharField()
    total_questions = serializers.IntegerField()
    correct_answers = serializers.IntegerField()
    wrong_answers = serializers.IntegerField()
    total_marks = serializers.FloatField()
    obtained_marks = serializers.FloatField()
    percentage = serializers.FloatField()
    status = serializers.ChoiceField(choices=["passed", "failed"])


class ErrorResponseSerializer(serializers.Serializer):
    detail = serializers.CharField()
