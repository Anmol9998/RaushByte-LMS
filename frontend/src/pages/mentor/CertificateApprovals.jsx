import { useCallback, useEffect, useState } from "react";
import {
  Award,
  CheckCircle,
  Download,
  Eye,
  FileText,
  RefreshCw,
  XCircle,
} from "lucide-react";

import {
  getCertificates,
  approveCertificate,
  rejectCertificate,
  viewCertificatePDF,
  downloadCertificatePDF,
} from "../../services/modules/certificates.service";

import "../student/Certificates.css";

const getList = (data) => (Array.isArray(data) ? data : data?.results || []);

function CertificateApprovals() {
  const [certificates, setCertificates] = useState([]);
  const [loading, setLoading] = useState(true);
  const [reviewingId, setReviewingId] = useState(null);
  const [previewingId, setPreviewingId] = useState(null);
  const [downloadingId, setDownloadingId] = useState(null);
  const [rejectingId, setRejectingId] = useState(null);
  const [rejectionReason, setRejectionReason] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const loadCertificates = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      const data = await getCertificates();
      setCertificates(getList(data));
    } catch (err) {
      setError(err?.detail || "Unable to load certificates.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadCertificates();
  }, [loadCertificates]);

  const handleApprove = async (certificate) => {
    if (
      !window.confirm(`Approve certificate ${certificate.certificate_number}?`)
    ) {
      return;
    }

    try {
      setReviewingId(certificate.id);
      setError("");
      setSuccess("");

      await approveCertificate(certificate.id);

      setSuccess(
        `${certificate.student_name}'s certificate has been approved.`,
      );

      setRejectingId(null);
      setRejectionReason("");

      await loadCertificates();
    } catch (err) {
      setError(err?.detail || "Unable to approve certificate.");
    } finally {
      setReviewingId(null);
    }
  };

  const handleReject = async (certificate) => {
    if (!rejectionReason.trim()) {
      setError("Please enter a reason before rejecting the certificate.");
      return;
    }

    if (
      !window.confirm(`Reject certificate ${certificate.certificate_number}?`)
    ) {
      return;
    }

    try {
      setReviewingId(certificate.id);
      setError("");
      setSuccess("");

      await rejectCertificate(certificate.id, rejectionReason);

      setSuccess(
        `${certificate.student_name}'s certificate has been rejected.`,
      );

      setRejectingId(null);
      setRejectionReason("");

      await loadCertificates();
    } catch (err) {
      setError(err?.detail || "Unable to reject certificate.");
    } finally {
      setReviewingId(null);
    }
  };

  const handleViewPDF = async (certificate) => {
    // Open the window immediately to avoid popup blocking.
    const previewWindow = window.open("", "_blank");

    if (!previewWindow) {
      setError("Please allow pop-ups to preview the certificate.");
      return;
    }

    try {
      setPreviewingId(certificate.id);
      setError("");

      previewWindow.document.title = "Loading certificate...";

      const blob = await viewCertificatePDF(certificate.id);
      const pdfUrl = URL.createObjectURL(blob);

      previewWindow.location.href = pdfUrl;

      // Give the browser time to load the PDF before releasing the URL.
      window.setTimeout(() => URL.revokeObjectURL(pdfUrl), 60000);
    } catch (err) {
      previewWindow.close();
      setError(err?.detail || "Unable to preview certificate.");
    } finally {
      setPreviewingId(null);
    }
  };

  const handleDownloadPDF = async (certificate) => {
    try {
      setDownloadingId(certificate.id);
      setError("");

      const blob = await downloadCertificatePDF(certificate.id);
      const pdfUrl = URL.createObjectURL(blob);

      const link = document.createElement("a");
      link.href = pdfUrl;
      link.download = `${certificate.certificate_number}.pdf`;

      document.body.appendChild(link);
      link.click();
      link.remove();

      window.setTimeout(() => URL.revokeObjectURL(pdfUrl), 1000);
    } catch (err) {
      setError(err?.detail || "Unable to download certificate.");
    } finally {
      setDownloadingId(null);
    }
  };

  if (loading) {
    return (
      <section className="certificates-page">
        <p>Loading certificates...</p>
      </section>
    );
  }

  const pending = certificates.filter(
    (certificate) => certificate.status === "generated",
  );

  const reviewed = certificates.filter(
    (certificate) =>
      certificate.status === "approved" || certificate.status === "rejected",
  );

  return (
    <section className="certificates-page">
      <header className="certificates-header">
        <div>
          <p className="dashboard-eyebrow">MENTOR WORKSPACE</p>
          <h1>Certificate Approvals</h1>
          <p>Review student certificates and approve or reject them.</p>
        </div>

        <button
          type="button"
          className="certificates-refresh"
          onClick={loadCertificates}
          disabled={loading}
        >
          <RefreshCw size={17} />
          Refresh
        </button>
      </header>

      {error && <div className="certificates-message error">{error}</div>}

      {success && <div className="certificates-message success">{success}</div>}

      <div className="certificate-approval-count">
        {pending.length} certificate
        {pending.length !== 1 ? "s" : ""} awaiting review
      </div>

      {pending.length === 0 ? (
        <div className="certificates-empty">
          <Award size={42} />
          <h3>No pending certificates</h3>
          <p>Newly generated student certificates will appear here.</p>
        </div>
      ) : (
        <div className="certificates-grid">
          {pending.map((certificate) => {
            const isReviewing = reviewingId === certificate.id;
            const isRejecting = rejectingId === certificate.id;

            return (
              <article className="certificate-card" key={certificate.id}>
                <div className="certificate-card-icon">
                  <Award size={27} />
                </div>

                <h3>{certificate.course_name}</h3>

                <p>
                  <strong>Student:</strong> {certificate.student_name}
                </p>

                <p className="certificate-number">
                  {certificate.certificate_number}
                </p>

                <div className="certificate-actions">
                  <button
                    type="button"
                    className="certificate-download"
                    onClick={() => handleViewPDF(certificate)}
                    disabled={previewingId === certificate.id}
                  >
                    <Eye size={17} />
                    {previewingId === certificate.id
                      ? "Opening..."
                      : "View PDF"}
                  </button>

                  <button
                    type="button"
                    className="certificate-download"
                    onClick={() => handleDownloadPDF(certificate)}
                    disabled={downloadingId === certificate.id}
                  >
                    <Download size={17} />
                    {downloadingId === certificate.id
                      ? "Downloading..."
                      : "Download"}
                  </button>
                </div>

                <button
                  type="button"
                  className="certificate-generate"
                  onClick={() => handleApprove(certificate)}
                  disabled={isReviewing || isRejecting}
                >
                  <CheckCircle size={17} />
                  {isReviewing ? "Processing..." : "Approve Certificate"}
                </button>

                {!isRejecting ? (
                  <button
                    type="button"
                    className="certificate-reject-button"
                    onClick={() => {
                      setError("");
                      setRejectingId(certificate.id);
                      setRejectionReason("");
                    }}
                    disabled={isReviewing}
                  >
                    <XCircle size={17} />
                    Reject Certificate
                  </button>
                ) : (
                  <div className="certificate-rejection-form">
                    <label htmlFor={`rejection-${certificate.id}`}>
                      Reason for rejection
                    </label>

                    <textarea
                      id={`rejection-${certificate.id}`}
                      value={rejectionReason}
                      onChange={(event) =>
                        setRejectionReason(event.target.value)
                      }
                      placeholder="Explain what the student needs to correct..."
                      rows={4}
                      required
                    />

                    <button
                      type="button"
                      className="certificate-reject-button"
                      onClick={() => handleReject(certificate)}
                      disabled={isReviewing || !rejectionReason.trim()}
                    >
                      <XCircle size={17} />
                      {isReviewing ? "Rejecting..." : "Confirm Rejection"}
                    </button>

                    <button
                      type="button"
                      className="certificates-refresh"
                      onClick={() => {
                        setRejectingId(null);
                        setRejectionReason("");
                        setError("");
                      }}
                      disabled={isReviewing}
                    >
                      Cancel
                    </button>
                  </div>
                )}
              </article>
            );
          })}
        </div>
      )}

      {reviewed.length > 0 && (
        <div className="certificate-reviewed-section">
          <h2>Previously Reviewed</h2>

          <div className="certificates-grid">
            {reviewed.map((certificate) => (
              <article className="certificate-card" key={certificate.id}>
                <div className="certificate-card-icon">
                  <FileText size={27} />
                </div>

                <h3>{certificate.course_name}</h3>

                <p>
                  <strong>Student:</strong> {certificate.student_name}
                </p>

                <p className="certificate-number">
                  {certificate.certificate_number}
                </p>

                <p>
                  <strong>Status:</strong>{" "}
                  {certificate.status === "approved" ? "Approved" : "Rejected"}
                </p>

                {certificate.status === "rejected" &&
                  certificate.rejection_reason && (
                    <p className="certificate-rejection-reason">
                      <strong>Rejection reason:</strong>{" "}
                      {certificate.rejection_reason}
                    </p>
                  )}
              </article>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}

export default CertificateApprovals;
