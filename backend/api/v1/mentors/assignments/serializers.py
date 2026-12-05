from rest_framework import serializers
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field

from assignments.models import Assignment, AssignmentSubmission


class AssignmentSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()
    created_by_id = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Assignment
        fields = [
            "id", "created_by_id", "title", "description", "course", "module_id",
            "total_marks", "passing_marks", "due_date", "allow_resubmission",
            "max_attempts", "status", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_by_id", "created_at", "updated_at"]

    @extend_schema_field(OpenApiTypes.STR)
    def get_id(self, obj) -> str:
        return str(obj.id)

    @extend_schema_field(OpenApiTypes.STR)
    def get_created_by_id(self, obj) -> str:
        return str(obj.created_by.id)

    def validate(self, attrs):
        total = attrs.get("total_marks") or getattr(self.instance, "total_marks", 0)
        passing = attrs.get("passing_marks") or getattr(self.instance, "passing_marks", 0)
        if passing and total and passing > total:
            raise serializers.ValidationError("Passing marks cannot exceed total marks.")
        return attrs


class AssignmentSubmissionSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()
    student_id = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = AssignmentSubmission
        fields = [
            "id", "student_id", "file_url", "submitted_at", "attempt_number",
            "marks_obtained", "feedback", "status", "graded_by", "graded_at",
        ]
        read_only_fields = ["id", "student_id", "submitted_at", "graded_by", "graded_at"]

    @extend_schema_field(OpenApiTypes.STR)
    def get_id(self, obj) -> str:
        return str(obj.id)

    @extend_schema_field(OpenApiTypes.STR)
    def get_student_id(self, obj) -> str:
        return str(obj.student.id)


class GradeSubmissionSerializer(serializers.Serializer):
    marks_obtained = serializers.IntegerField(min_value=0)
    feedback = serializers.CharField(required=False, allow_blank=True, default="")
    status = serializers.ChoiceField(choices=["graded", "resubmission_requested", "finalized"], default="graded")
