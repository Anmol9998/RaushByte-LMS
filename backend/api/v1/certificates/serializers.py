from rest_framework import serializers
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field

from certificates.models import Certificate


class CertificateSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()
    pdf_url = serializers.SerializerMethodField()

    class Meta:
        model = Certificate
        fields = [
            "id",
            "enrollment",
            "certificate_number",
            "student_name",
            "course_name",
            "start_date",
            "end_date",
            "issue_date",
            "status",
            "rejection_reason",
            "generated_by",
            "approved_by",
            "pdf_url",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "certificate_number",
            "issue_date",
            "status",
            "rejection_reason",
            "generated_by",
            "approved_by",
            "pdf_url",
            "created_at",
            "updated_at",
        ]

    @extend_schema_field(OpenApiTypes.STR)
    def get_id(self, obj):
        return str(obj.id)

    @extend_schema_field(OpenApiTypes.URI)
    def get_pdf_url(self, obj):
        request = self.context.get("request")

        if not request or not obj.pdf_file:
            return None

        user = request.user
        user_role = getattr(user, "role", None)

        # Students can access only their own approved certificates.
        if user_role == "student":
            if obj.enrollment.student_id != user.id:
                return None

            if obj.status not in [
                Certificate.STATUS_APPROVED,
                Certificate.STATUS_ISSUED,
            ]:
                return None

        # Mentors can preview certificates only for their assigned courses.
        elif user_role == "mentor":
            from mentors.models import MentorCourseAssignment

            is_assigned = MentorCourseAssignment.objects.filter(
                mentor=user,
                course=obj.enrollment.course,
                is_active=True,
                is_deleted=False,
            ).exists()

            if not is_assigned:
                return None

        elif user_role != "admin":
            return None

        url = f"/api/v1/certificates/{obj.id}/pdf/"

        return request.build_absolute_uri(url)

    def to_representation(self, instance):
        data = super().to_representation(instance)

        data["enrollment"] = str(instance.enrollment.id)

        data["generated_by"] = (
            str(instance.generated_by.id) if instance.generated_by else None
        )

        data["approved_by"] = (
            str(instance.approved_by.id) if instance.approved_by else None
        )

        return data
