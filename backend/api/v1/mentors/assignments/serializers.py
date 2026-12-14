
from rest_framework import serializers

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    extend_schema_field,
    extend_schema_serializer,
)

from assignments.models import Assignment, AssignmentSubmission


@extend_schema_serializer(component_name="MentorAssignment")
class MentorAssignmentSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()
    created_by_id = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Assignment
        fields = [
            "id",
            "created_by_id",
            "title",
            "description",
            "course",
            "module_id",
            "total_marks",
            "passing_marks",
            "due_date",
            "allow_resubmission",
            "max_attempts",
            "status",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_by_id",
            "created_at",
            "updated_at",
        ]

    @extend_schema_field(OpenApiTypes.STR)
    def get_id(self, obj) -> str:
        return str(obj.id)

    @extend_schema_field(OpenApiTypes.STR)
    def get_created_by_id(self, obj) -> str:
        return str(obj.created_by.id)

    def validate(self, attrs):
        total = attrs.get(
            "total_marks",
            getattr(self.instance, "total_marks", 0),
        )

        passing = attrs.get(
            "passing_marks",
            getattr(self.instance, "passing_marks", 0),
        )

        if passing and total and passing > total:
            raise serializers.ValidationError(
                "Passing marks cannot exceed total marks."
            )

        return attrs


@extend_schema_serializer(component_name="MentorAssignmentSubmission")
class AssignmentSubmissionSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()
    student_id = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = AssignmentSubmission
        fields = [
            "id",
            "student_id",
            "file_url",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "student_id",
            "file_url",
            "created_at",
        ]

    @extend_schema_field(OpenApiTypes.STR)
    def get_id(self, obj) -> str:
        return str(obj.id)

    @extend_schema_field(OpenApiTypes.STR)
    def get_student_id(self, obj) -> str:
        return str(obj.student.id)


class GradeSubmissionSerializer(serializers.Serializer):
    marks_obtained = serializers.IntegerField(min_value=0)

    feedback = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
    )

    status = serializers.ChoiceField(
        choices=[
            "graded",
            "resubmission_requested",
            "finalized",
        ],
        default="graded",
    )


class SubmissionFeedbackSerializer(serializers.Serializer):
    feedback = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
    )


# Standard response serializers for mentor assignment endpoints.

class AssignmentActionResponseSerializer(serializers.Serializer):
    detail = serializers.CharField()


class AssignmentStatisticsSerializer(serializers.Serializer):
    assignment_id = serializers.CharField()
    total_submissions = serializers.IntegerField()
    graded = serializers.IntegerField()
    pending = serializers.IntegerField()
