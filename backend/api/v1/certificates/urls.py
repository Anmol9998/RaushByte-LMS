from django.urls import path

from api.v1.certificates.views import (
    CertificateListView,
    GenerateCertificateView,
    ApproveCertificateView,
    CertificatePDFView,
)

urlpatterns = [
    path("", CertificateListView.as_view(), name="certificate-list"),
    path("generate/", GenerateCertificateView.as_view(), name="certificate-generate"),
    path(
        "<str:pk>/approve/",
        ApproveCertificateView.as_view(),
        name="certificate-approve",
    ),
    path("<str:pk>/pdf/", CertificatePDFView.as_view(), name="certificate-pdf"),
]
