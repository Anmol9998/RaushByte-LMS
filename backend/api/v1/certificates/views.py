import uuid
from datetime import date

from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from certificates.models import Certificate
from enrollments.models import Enrollment
from api.v1.certificates.serializers import CertificateSerializer


def generate_certificate_number():
    return f"RB-LMS-{date.today().year}-{uuid.uuid4().hex[:8].upper()}"


class GenerateCertificateView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CertificateSerializer

    def post(self, request):
        if getattr(request.user, "role", None) != "admin":
            return Response(
                {"detail": "Only admin can generate certificates."},
                status=status.HTTP_403_FORBIDDEN,
            )

        enrollment_id = request.data.get("enrollment_id")
        if not enrollment_id:
            return Response(
                {"detail": "enrollment_id is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        enrollment = get_object_or_404(Enrollment, id=enrollment_id)

        if enrollment.status != "completed":
            return Response(
                {"detail": "Certificate can be generated only for completed enrollments."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if hasattr(enrollment, "certificate"):
            return Response(
                {"detail": "Certificate already exists for this enrollment."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        certificate = Certificate.objects.create(
            enrollment=enrollment,
            certificate_number=generate_certificate_number(),
            student_name=enrollment.student.get_full_name() or enrollment.student.username,
            course_name=enrollment.course.title,
            start_date=enrollment.enrolled_at.date() if enrollment.enrolled_at else date.today(),
            end_date=enrollment.completed_at.date() if enrollment.completed_at else date.today(),
            status=Certificate.STATUS_GENERATED,
            generated_by=request.user,
        )

        serializer = CertificateSerializer(certificate)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ApproveCertificateView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CertificateSerializer

    def post(self, request, pk):
        if getattr(request.user, "role", None) != "mentor":
            return Response(
                {"detail": "Only mentor can approve certificates."},
                status=status.HTTP_403_FORBIDDEN,
            )

        certificate = get_object_or_404(Certificate, pk=pk)

        if certificate.status != Certificate.STATUS_GENERATED:
            return Response(
                {"detail": "Only generated certificates can be approved."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        approved = request.data.get("approved", True)
        if approved:
            certificate.status = Certificate.STATUS_APPROVED
            certificate.approved_by = request.user
            certificate.save(update_fields=["status", "approved_by", "updated_at"])
        else:
            certificate.status = Certificate.STATUS_REJECTED
            certificate.approved_by = request.user
            certificate.save(update_fields=["status", "approved_by", "updated_at"])

        serializer = CertificateSerializer(certificate)
        return Response(serializer.data, status=status.HTTP_200_OK)


class CertificateListView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CertificateSerializer

    def get(self, request):
        if getattr(request.user, "role", None) == "student":
            certificates = Certificate.objects.filter(enrollment__student=request.user)
        else:
            certificates = Certificate.objects.all()

        serializer = CertificateSerializer(certificates, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)