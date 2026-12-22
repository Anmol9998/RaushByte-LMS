from rest_framework import serializers
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    extend_schema_field,
    extend_schema_serializer,
)

from assignments.models import Assignment
from submissions.models import Submission
from courses.models import Course, Module


class StringPrimaryKeyRelatedField(serializers.PrimaryKeyRelatedField):
    def to_representation(self, value):
        return str(value.pk)


@extend_schema_serializer(component_name="MentorAssignment")
class MentorAssignmentSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()
    created_by_id = serializers.SerializerMethodField(read_only=True)

    course = StringPrimaryKeyRelatedField(queryset=Course.objects.all())

    module = StringPrimaryKeyRelatedField(
        queryset=Module.objects.all(),
        required=False,
        allow_null=True,
    )

    class Meta:
        model = Assignment
        fields = [
            "id",
            "created_by_id",
            "title",
            "description",
            "course",
            "module",
            "total_marks",
            "passing_marks",
            "due_date",
            "allow_resubmission",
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
    def get_id(self, obj):
        return str(obj.id)

    @extend_schema_field(OpenApiTypes.STR)
    def get_created_by_id(self, obj):
        return str(obj.created_by_id)

    def validate(self, attrs):
        course = attrs.get(
            "course",
            getattr(self.instance, "course", None),
        )
        module = attrs.get(
            "module",
            getattr(self.instance, "module", None),
        )

        total = attrs.get(
            "total_marks",
            getattr(self.instance, "total_marks", 100),
        )
        passing = attrs.get(
            "passing_marks",
            getattr(self.instance, "passing_marks", 50),
        )

        if module and course and module.course_id != course.id:
            raise serializers.ValidationError(
                {"module": "Selected module does not belong to this course."}
            )

        if passing > total:
            raise serializers.ValidationError(
                {"passing_marks": "Passing marks cannot exceed total marks."}
            )

        return attrs


@extend_schema_serializer(component_name="MentorAssignmentSubmission")
class AssignmentSubmissionSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()
    assignment_id = serializers.SerializerMethodField()
    assignment_title = serializers.SerializerMethodField()
    student = serializers.SerializerMethodField()
    reviewed_by = serializers.SerializerMethodField()

    @extend_schema_field(OpenApiTypes.STR)
    def get_assignment_id(self, obj):
        return str(obj.assignment_id)

    @extend_schema_field(OpenApiTypes.STR)
    def get_assignment_title(self, obj):
        return obj.assignment.title

    class Meta:
        model = Submission
        fields = [
            "id",
            "assignment_id",
            "assignment_title",
            "student",
            "text_answer",
            "file",
            "status",
            "submitted_at",
            "marks_obtained",
            "feedback",
            "is_graded",
            "reviewed_by",
            "reviewed_at",
            "updated_at",
        ]
        read_only_fields = fields

    @extend_schema_field(OpenApiTypes.STR)
    def get_id(self, obj):
        return str(obj.id)

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_student(self, obj):
        return {
            "id": str(obj.student_id),
            "name": obj.student.get_full_name() or obj.student.username,
            "email": obj.student.email,
        }

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_reviewed_by(self, obj):
        if not obj.reviewed_by:
            return None

        return {
            "id": str(obj.reviewed_by_id),
            "name": (obj.reviewed_by.get_full_name() or obj.reviewed_by.username),
            "email": obj.reviewed_by.email,
        }


class GradeSubmissionSerializer(serializers.Serializer):
    marks_obtained = serializers.IntegerField(min_value=0)

    feedback = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
    )

    status = serializers.ChoiceField(
        choices=["graded", "reviewed"],
        default="graded",
    )


class SubmissionFeedbackSerializer(serializers.Serializer):
    feedback = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
    )


class AssignmentActionResponseSerializer(serializers.Serializer):
    detail = serializers.CharField()


class AssignmentStatisticsSerializer(serializers.Serializer):
    assignment_id = serializers.CharField()
    total_submissions = serializers.IntegerField()
    graded = serializers.IntegerField()
    pending = serializers.IntegerField()
