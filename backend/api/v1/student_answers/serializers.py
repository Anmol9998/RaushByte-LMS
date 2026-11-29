from rest_framework import serializers
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field

from quizzes.models import StudentAnswer, QuizAttempt, Question, Option


class StudentAnswerSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()

    quiz_attempt = serializers.PrimaryKeyRelatedField(
        queryset=QuizAttempt.objects.all()
    )

    question = serializers.PrimaryKeyRelatedField(queryset=Question.objects.all())

    selected_options = serializers.PrimaryKeyRelatedField(
        queryset=Option.objects.all(),
        many=True,
        required=False,
        allow_empty=True,
    )

    class Meta:
        model = StudentAnswer
        fields = [
            "id",
            "quiz_attempt",
            "question",
            "selected_options",
            "is_correct",
            "marks_obtained",
            "answered_at",
        ]

        read_only_fields = [
            "id",
            "answered_at",
            "is_correct",
            "marks_obtained",
        ]

    @extend_schema_field(OpenApiTypes.STR)
    def get_id(self, obj):
        return str(obj.id)

    def validate(self, attrs):
        question = attrs.get("question", getattr(self.instance, "question", None))
        quiz_attempt = attrs.get(
            "quiz_attempt",
            getattr(self.instance, "quiz_attempt", None),
        )
        selected_options = attrs.get(
            "selected_options",
            list(self.instance.selected_options.all()) if self.instance else [],
        )

        if quiz_attempt and question:
            if question.quiz_id != quiz_attempt.quiz_id:
                raise serializers.ValidationError(
                    "This question does not belong to the attempt's quiz."
                )

            if quiz_attempt.status != "in_progress":
                raise serializers.ValidationError(
                    "Answers can only be saved for an in-progress attempt."
                )

        for option in selected_options:
            if option.question_id != question.id:
                raise serializers.ValidationError(
                    "Every selected option must belong to this question."
                )

            if not option.is_active:
                raise serializers.ValidationError(
                    "Inactive options cannot be selected."
                )

        return attrs

    def create(self, validated_data):
        selected_options = validated_data.pop("selected_options", [])
        answer = StudentAnswer.objects.create(**validated_data)
        answer.selected_options.set(selected_options)
        return answer

    def update(self, instance, validated_data):
        selected_options = validated_data.pop("selected_options", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.save()

        if selected_options is not None:
            instance.selected_options.set(selected_options)

        return instance

    def to_representation(self, instance):
        data = super().to_representation(instance)

        data["quiz_attempt"] = str(instance.quiz_attempt.id)

        data["question"] = {
            "id": str(instance.question.id),
            "question_text": instance.question.question_text,
        }

        data["selected_options"] = [
            {
                "id": str(option.id),
                "option_text": option.option_text,
            }
            for option in instance.selected_options.all()
        ]

        return data
