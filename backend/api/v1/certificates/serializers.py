from rest_framework import serializers
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field

from certificates.models import Certificate


class CertificateSerializer(serializers.ModelSerializer):
    id = serializers.SerializerMethodField()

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
            "generated_by",
            "approved_by",
            "pdf_file",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "certificate_number",
            "issue_date",
            "generated_by",
            "approved_by",
            "created_at",
            "updated_at",
        ]

    @extend_schema_field(OpenApiTypes.STR)
    def get_id(self, obj):
        return str(obj.id)

    def to_representation(self, instance):
        data = super().to_representation(instance)

        data["enrollment"] = str(instance.enrollment.id)

        data["generated_by"] = (
            str(instance.generated_by.id)
            if instance.generated_by
            else None
        )

        data["approved_by"] = (
            str(instance.approved_by.id)
            if instance.approved_by
            else None
        )

        return data