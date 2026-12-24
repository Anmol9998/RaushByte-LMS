import uuid
from datetime import date
from io import BytesIO
from xml.sax.saxutils import escape

from django.core.files.base import ContentFile
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.db import transaction

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    HRFlowable,
)

from certificates.models import Certificate
from enrollments.models import Enrollment
from api.v1.certificates.serializers import CertificateSerializer

from courses.models import Lesson
from assignments.models import Assignment
from quizzes.models import Quiz, QuizResult
from submissions.models import Submission
from progress.models import LessonCompletion
from mentors.models import MentorCourseAssignment


def generate_certificate_number():
    return f"RB-LMS-{date.today().year}-{uuid.uuid4().hex[:8].upper()}"


def mentor_can_review_certificate(user, certificate):
    """Check whether the mentor is actively assigned to this certificate's course."""
    return MentorCourseAssignment.objects.filter(
        mentor=user,
        course=certificate.enrollment.course,
        is_active=True,
        is_deleted=False,
    ).exists()


def check_certificate_eligibility(enrollment):
    """
    Verify that the student has completed all required course activities.
    """

    course = enrollment.course
    student = enrollment.student

    lessons = Lesson.objects.filter(
        module__course=course,
        is_active=True,
    )

    quizzes = Quiz.objects.filter(
        module__course=course,
        is_active=True,
    )

    assignments = Assignment.objects.filter(
        course=course,
        is_deleted=False,
    )

    lesson_ids = list(lessons.values_list("id", flat=True))
    quiz_ids = list(quizzes.values_list("id", flat=True))
    assignment_list = list(assignments)

    completed_lesson_ids = set(
        LessonCompletion.objects.filter(
            enrollment=enrollment,
            is_active=True,
            lesson_id__in=lesson_ids,
        ).values_list("lesson_id", flat=True)
    )

    missing_lessons = [
        str(lesson_id)
        for lesson_id in lesson_ids
        if lesson_id not in completed_lesson_ids
    ]

    passed_quiz_ids = set(
        QuizResult.objects.filter(
            quiz_attempt__student=student,
            quiz_attempt__quiz_id__in=quiz_ids,
            status="passed",
        ).values_list("quiz_attempt__quiz_id", flat=True)
    )

    missing_quizzes = [
        str(quiz_id) for quiz_id in quiz_ids if quiz_id not in passed_quiz_ids
    ]

    failed_assignments = []

    for assignment in assignment_list:
        submission = (
            Submission.objects.filter(
                assignment=assignment,
                student=student,
                is_active=True,
                is_graded=True,
                status="graded",
                marks_obtained__isnull=False,
            )
            .order_by("-reviewed_at")
            .first()
        )

        if submission is None or submission.marks_obtained < assignment.passing_marks:
            failed_assignments.append(str(assignment.id))

    has_requirements = bool(lesson_ids or quiz_ids or assignment_list)

    eligible = (
        has_requirements
        and not missing_lessons
        and not missing_quizzes
        and not failed_assignments
    )

    return {
        "eligible": eligible,
        "missing_lessons": missing_lessons,
        "missing_quizzes": missing_quizzes,
        "incomplete_assignments": failed_assignments,
    }


def generate_certificate_pdf(certificate):
    """Generate a PDF certificate and return its bytes."""

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=0.7 * inch,
        leftMargin=0.7 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "CertificateTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=30,
        leading=36,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#1E3A8A"),
        spaceAfter=18,
    )

    subtitle_style = ParagraphStyle(
        "CertificateSubtitle",
        parent=styles["Normal"],
        fontSize=15,
        leading=22,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#475569"),
    )

    name_style = ParagraphStyle(
        "StudentName",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=27,
        leading=34,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#EA580C"),
        spaceBefore=12,
        spaceAfter=12,
    )

    course_style = ParagraphStyle(
        "CourseName",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=27,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#1E3A8A"),
        spaceBefore=10,
        spaceAfter=10,
    )

    body_style = ParagraphStyle(
        "CertificateBody",
        parent=styles["Normal"],
        fontSize=13,
        leading=21,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#334155"),
    )

    small_style = ParagraphStyle(
        "CertificateDetails",
        parent=styles["Normal"],
        fontSize=9,
        leading=14,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#64748B"),
    )

    student_name = escape(certificate.student_name)
    course_name = escape(certificate.course_name)

    story = [
        Spacer(1, 0.35 * inch),
        Paragraph("CERTIFICATE OF COMPLETION", title_style),
        HRFlowable(
            width="65%",
            thickness=2,
            color=colors.HexColor("#F97316"),
            hAlign="CENTER",
        ),
        Spacer(1, 0.3 * inch),
        Paragraph("This certificate is proudly presented to", subtitle_style),
        Spacer(1, 0.15 * inch),
        Paragraph(student_name, name_style),
        Paragraph(
            "for successfully completing the course",
            body_style,
        ),
        Spacer(1, 0.15 * inch),
        Paragraph(course_name, course_style),
        Spacer(1, 0.2 * inch),
        Paragraph(
            "We appreciate your dedication and commitment to learning.",
            body_style,
        ),
        Spacer(1, 0.45 * inch),
        HRFlowable(
            width="80%",
            thickness=0.8,
            color=colors.HexColor("#CBD5E1"),
            hAlign="CENTER",
        ),
        Spacer(1, 0.2 * inch),
        Paragraph(
            f"Certificate Number: {escape(certificate.certificate_number)}"
            f"<br/>Issue Date: {certificate.issue_date.strftime('%d %B %Y')}"
            f"<br/>Course Start Date: {certificate.start_date.strftime('%d %B %Y')}"
            f"<br/>Course Completion Date: {certificate.end_date.strftime('%d %B %Y')}",
            small_style,
        ),
    ]

    document.build(story)

    pdf_bytes = buffer.getvalue()
    buffer.close()

    return pdf_bytes


class GenerateCertificateView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CertificateSerializer

    @transaction.atomic
    def post(self, request):
        user_role = getattr(request.user, "role", None)

        if user_role not in ["student", "admin"]:
            return Response(
                {"detail": "Only students and admins can generate certificates."},
                status=status.HTTP_403_FORBIDDEN,
            )

        enrollment_id = request.data.get("enrollment_id")

        if not enrollment_id:
            return Response(
                {"detail": "enrollment_id is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        enrollment = get_object_or_404(
            Enrollment.objects.select_related("student", "course"),
            id=enrollment_id,
            is_active=True,
        )

        if user_role == "student" and enrollment.student_id != request.user.id:
            return Response(
                {"detail": "You cannot generate a certificate for another student."},
                status=status.HTTP_403_FORBIDDEN,
            )

        eligibility = check_certificate_eligibility(enrollment)

        if not eligibility["eligible"]:
            return Response(
                {
                    "detail": "You have not completed all course requirements.",
                    "missing_lessons": eligibility["missing_lessons"],
                    "missing_quizzes": eligibility["missing_quizzes"],
                    "incomplete_assignments": eligibility["incomplete_assignments"],
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        today = date.today()

        certificate, created = Certificate.objects.get_or_create(
            enrollment=enrollment,
            defaults={
                "certificate_number": generate_certificate_number(),
                "student_name": (
                    enrollment.student.get_full_name() or enrollment.student.username
                ),
                "course_name": enrollment.course.title,
                "start_date": (
                    enrollment.enrolled_at.date() if enrollment.enrolled_at else today
                ),
                "end_date": (
                    enrollment.completed_at.date() if enrollment.completed_at else today
                ),
                "status": Certificate.STATUS_GENERATED,
                "generated_by": request.user,
            },
        )

        # Never overwrite an approved or issued certificate.
        if certificate.status in [
            Certificate.STATUS_APPROVED,
            Certificate.STATUS_ISSUED,
        ]:
            serializer = CertificateSerializer(
                certificate,
                context={"request": request},
            )
            return Response(serializer.data, status=status.HTTP_200_OK)

        if not created:
            certificate.student_name = (
                enrollment.student.get_full_name() or enrollment.student.username
            )
            certificate.course_name = enrollment.course.title
            certificate.start_date = (
                enrollment.enrolled_at.date() if enrollment.enrolled_at else today
            )
            certificate.end_date = (
                enrollment.completed_at.date() if enrollment.completed_at else today
            )

            # Regenerate rejected certificates for another mentor review.
            if certificate.status == Certificate.STATUS_REJECTED:
                certificate.status = Certificate.STATUS_GENERATED
                certificate.approved_by = None
                certificate.rejection_reason = ""

            if not certificate.generated_by:
                certificate.generated_by = request.user

        # Generate a fresh PDF when creating or resubmitting.
        if (
            created
            or not certificate.pdf_file
            or certificate.status == Certificate.STATUS_GENERATED
        ):
            pdf_bytes = generate_certificate_pdf(certificate)

            filename = f"{certificate.certificate_number}.pdf"

            certificate.pdf_file.save(
                filename,
                ContentFile(pdf_bytes),
                save=False,
            )

        certificate.save()

        serializer = CertificateSerializer(
            certificate,
            context={"request": request},
        )

        response_status = status.HTTP_201_CREATED if created else status.HTTP_200_OK

        return Response(serializer.data, status=response_status)


class ApproveCertificateView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CertificateSerializer

    def post(self, request, pk):
        if getattr(request.user, "role", None) != "mentor":
            return Response(
                {"detail": "Only mentors can review certificates."},
                status=status.HTTP_403_FORBIDDEN,
            )

        certificate = get_object_or_404(
            Certificate.objects.select_related("enrollment__course"),
            pk=pk,
        )

        if not mentor_can_review_certificate(request.user, certificate):
            return Response(
                {"detail": "You are not assigned to this certificate's course."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if certificate.status != Certificate.STATUS_GENERATED:
            return Response(
                {"detail": "Only generated certificates can be reviewed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        approved = request.data.get("approved", True)

        if not isinstance(approved, bool):
            return Response(
                {"detail": "The approved field must be true or false."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        rejection_reason = str(request.data.get("rejection_reason", "")).strip()

        if not approved and not rejection_reason:
            return Response(
                {"detail": "A rejection reason is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        certificate.approved_by = request.user

        if approved:
            certificate.status = Certificate.STATUS_APPROVED
            certificate.rejection_reason = ""
        else:
            certificate.status = Certificate.STATUS_REJECTED
            certificate.rejection_reason = rejection_reason

        certificate.save(
            update_fields=[
                "status",
                "approved_by",
                "rejection_reason",
                "updated_at",
            ]
        )

        serializer = CertificateSerializer(
            certificate,
            context={"request": request},
        )

        return Response(serializer.data, status=status.HTTP_200_OK)


class CertificateListView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CertificateSerializer

    def get(self, request):
        user_role = getattr(request.user, "role", None)

        if user_role == "student":
            certificates = Certificate.objects.filter(enrollment__student=request.user)

        elif user_role == "mentor":
            assigned_course_ids = MentorCourseAssignment.objects.filter(
                mentor=request.user,
                is_active=True,
                is_deleted=False,
            ).values_list("course_id", flat=True)

            certificates = Certificate.objects.filter(
                enrollment__course_id__in=assigned_course_ids
            )

        elif user_role == "admin":
            certificates = Certificate.objects.all()

        else:
            return Response(
                {"detail": "You do not have permission to view certificates."},
                status=status.HTTP_403_FORBIDDEN,
            )

        certificates = certificates.select_related(
            "enrollment",
            "enrollment__student",
            "enrollment__course",
            "approved_by",
            "generated_by",
        )

        serializer = CertificateSerializer(
            certificates,
            many=True,
            context={"request": request},
        )

        return Response(serializer.data, status=status.HTTP_200_OK)


class CertificatePDFView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        certificate = get_object_or_404(
            Certificate.objects.select_related(
                "enrollment",
                "enrollment__student",
                "enrollment__course",
            ),
            pk=pk,
        )

        user_role = getattr(request.user, "role", None)

        if user_role == "student":
            # Students can access only their own approved certificates.
            if certificate.enrollment.student_id != request.user.id:
                return Response(
                    {"detail": "You cannot access another student's certificate."},
                    status=status.HTTP_403_FORBIDDEN,
                )

            if certificate.status not in [
                Certificate.STATUS_APPROVED,
                Certificate.STATUS_ISSUED,
            ]:
                return Response(
                    {"detail": "This certificate has not been approved yet."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        elif user_role == "mentor":
            if not mentor_can_review_certificate(request.user, certificate):
                return Response(
                    {"detail": "You are not assigned to this certificate's course."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        elif user_role != "admin":
            return Response(
                {"detail": "You do not have permission to access this certificate."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if not certificate.pdf_file:
            return Response(
                {"detail": "Certificate PDF is not available."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            pdf = certificate.pdf_file.open("rb")
        except (FileNotFoundError, OSError, ValueError):
            return Response(
                {"detail": "Certificate PDF could not be found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        download = request.query_params.get("download", "false").lower() == "true"

        response = FileResponse(
            pdf,
            content_type="application/pdf",
            as_attachment=download,
            filename=f"{certificate.certificate_number}.pdf",
        )

        return response
