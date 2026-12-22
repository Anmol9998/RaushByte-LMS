from rest_framework import serializers
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field

from submissions.models import Submission
from assignments.models import Assignment
from enrollments.models import Enrollment


class SubmissionSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()
    assignment = serializers.PrimaryKeyRelatedField(
        queryset=Assignment.objects.all(),
        required=True,
    )
    student = serializers.SerializerMethodField()
    reviewed_by = serializers.SerializerMethodField()

    class Meta:
        model = Submission
        fields = [
            "id",
            "assignment",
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
            "is_active",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "student",
            "status",
            "submitted_at",
            "marks_obtained",
            "feedback",
            "is_graded",
            "reviewed_by",
            "reviewed_at",
            "is_active",
            "updated_at",
        ]

    @extend_schema_field(OpenApiTypes.STR)
    def get_id(self, obj):
        return str(obj.id)

    @extend_schema_field(OpenApiTypes.OBJECT)
    def get_student(self, obj):
        if not obj.student:
            return None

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

    def validate(self, attrs):
        request = self.context.get("request")
        user = request.user if request else None

        if not user or not user.is_authenticated:
            raise serializers.ValidationError("Authentication is required.")

        if getattr(user, "role", "") != "student":
            raise serializers.ValidationError(
                "Only students can submit assignments through this endpoint."
            )

        assignment = attrs.get(
            "assignment",
            self.instance.assignment if self.instance else None,
        )

        if not assignment:
            raise serializers.ValidationError(
                {"assignment": "An assignment is required."}
            )

        if assignment.is_deleted or assignment.status != "published":
            raise serializers.ValidationError(
                {"assignment": "This assignment is not available for submission."}
            )

        enrollment_exists = Enrollment.objects.filter(
            student=user,
            course=assignment.course,
            is_active=True,
        ).exists()
        if not enrollment_exists:
            raise serializers.ValidationError(
                "You are not actively enrolled in this course."
            )

        if self.instance and assignment.id != self.instance.assignment_id:
            raise serializers.ValidationError(
                {
                    "assignment": "You cannot change the assignment of an existing submission."
                }
            )

        text_answer = attrs.get(
            "text_answer",
            self.instance.text_answer if self.instance else "",
        )
        uploaded_file = attrs.get(
            "file",
            self.instance.file if self.instance else None,
        )

        if not text_answer.strip() and not uploaded_file:
            raise serializers.ValidationError("Provide a text answer or upload a file.")

        return attrs

    def to_representation(self, instance):
        data = super().to_representation(instance)

        data["assignment"] = {
            "id": str(instance.assignment_id),
            "title": instance.assignment.title,
        }

        return data
