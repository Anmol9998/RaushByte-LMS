import { useCallback, useEffect, useState } from "react";
import {
  Award,
  Download,
  RefreshCw,
  FileCheck,
  AlertCircle,
  CheckCircle,
  Clock,
  BookOpen,
  ClipboardList,
  GraduationCap,
  Eye,
} from "lucide-react";

import { getMyEnrollments } from "../../services/modules/enrollment.service";
import {
  getCertificates,
  generateCertificate,
  viewCertificatePDF,
  downloadCertificatePDF,
} from "../../services/modules/certificates.service";
import { getModules, getLessons } from "../../services/modules/courses.service";
import { getQuizzes } from "../../services/modules/quizzes.service";
import { getStudentAssignments } from "../../services/modules/assignments.service";

import "./Certificates.css";

const getList = (data) => (Array.isArray(data) ? data : data?.results || []);

const getId = (value) =>
  typeof value === "object" && value !== null ? value.id : value;

const getErrorMessage = (error) => {
  if (typeof error === "string") return error;
  if (error?.detail) return error.detail;
  if (error?.message) return error.message;
  return "Something went wrong. Please try again.";
};

function Certificates() {
  const [enrollments, setEnrollments] = useState([]);
  const [certificates, setCertificates] = useState([]);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [generatingId, setGeneratingId] = useState(null);
  const [viewingId, setViewingId] = useState(null);
  const [downloadingId, setDownloadingId] = useState(null);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [requirementDetails, setRequirementDetails] = useState({
    enrollmentId: null,
    lessons: [],
    quizzes: [],
    assignments: [],
  });

  const loadData = useCallback(async (isRefresh = false) => {
    try {
      if (isRefresh) {
        setRefreshing(true);
      } else {
        setLoading(true);
      }

      setError("");

      const [enrollmentData, certificateData] = await Promise.all([
        getMyEnrollments(),
        getCertificates(),
      ]);

      const enrollmentList = getList(enrollmentData);
      const certificateList = getList(certificateData);

      setEnrollments(
        enrollmentList.filter(
          (item) => item.is_active !== false && item.status !== "dropped",
        ),
      );

      setCertificates(certificateList);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const getCertificate = (enrollmentId) =>
    certificates.find(
      (certificate) =>
        String(getId(certificate.enrollment)) === String(enrollmentId),
    );

  // Resolve incomplete requirement IDs into readable names.
  const loadRequirementDetails = async (enrollmentId, errorData) => {
    try {
      const enrollment = enrollments.find(
        (item) => String(item.id) === String(enrollmentId),
      );

      const courseId = getId(enrollment?.course);

      if (!courseId) {
        throw new Error("Unable to identify the enrolled course.");
      }

      const missingLessonIds = (errorData.missing_lessons || []).map(getId);
      const missingQuizIds = (errorData.missing_quizzes || []).map(getId);
      const missingAssignmentIds = (errorData.incomplete_assignments || []).map(
        getId,
      );

      const [moduleData, lessonData, assignmentData] = await Promise.all([
        getModules(),
        getLessons(),
        getStudentAssignments(),
      ]);

      const modules = getList(moduleData);
      const lessons = getList(lessonData);
      const assignments = getList(assignmentData);

      const courseModules = modules.filter(
        (module) =>
          String(getId(module.course)) === String(courseId) &&
          module.is_active !== false,
      );

      const moduleMap = new Map(
        courseModules.map((module) => [
          String(module.id),
          module.title || "Course module",
        ]),
      );

      const lessonDetails = missingLessonIds.map((id) => {
        const lesson = lessons.find((item) => String(item.id) === String(id));

        return {
          id,
          title: lesson?.title || `Lesson (${id})`,
          module:
            moduleMap.get(String(getId(lesson?.module))) || "Course lesson",
        };
      });

      const quizResults = await Promise.all(
        courseModules.map(async (module) => {
          try {
            const data = await getQuizzes(module.id);
            return getList(data);
          } catch (err) {
            console.error(
              `Unable to load quizzes for module ${module.id}:`,
              err,
            );
            return [];
          }
        }),
      );

      const allQuizzes = quizResults.flat();

      const quizDetails = missingQuizIds.map((id) => {
        const quiz = allQuizzes.find((item) => String(item.id) === String(id));

        return {
          id,
          title: quiz?.title || `Quiz (${id})`,
          module: moduleMap.get(String(getId(quiz?.module))) || "Course quiz",
        };
      });

      const assignmentDetails = missingAssignmentIds.map((id) => {
        const assignment = assignments.find(
          (item) => String(item.id) === String(id),
        );

        return {
          id,
          title: assignment?.title || `Assignment (${id})`,
          status: assignment?.status || "Incomplete",
        };
      });

      setRequirementDetails({
        enrollmentId,
        lessons: lessonDetails,
        quizzes: quizDetails,
        assignments: assignmentDetails,
      });
    } catch (err) {
      console.error("Unable to load requirement details:", err);

      setRequirementDetails({
        enrollmentId,
        lessons: [],
        quizzes: [],
        assignments: [],
      });
    }
  };

  const handleGenerate = async (enrollmentId) => {
    try {
      setGeneratingId(enrollmentId);
      setError("");
      setSuccess("");

      setRequirementDetails({
        enrollmentId: null,
        lessons: [],
        quizzes: [],
        assignments: [],
      });

      const existingCertificate = getCertificate(enrollmentId);

      await generateCertificate(enrollmentId);

      setSuccess(
        existingCertificate?.status === "rejected"
          ? "Your certificate has been resubmitted successfully and is awaiting mentor review."
          : "Your certificate has been generated successfully and is awaiting mentor approval.",
      );

      await loadData(true);
    } catch (err) {
      const detail = getErrorMessage(err);

      const hasRequirements =
        err?.missing_lessons ||
        err?.missing_quizzes ||
        err?.incomplete_assignments;

      const missingRequirements = [];

      if (err?.missing_lessons?.length) {
        missingRequirements.push("Complete all lessons");
      }

      if (err?.missing_quizzes?.length) {
        missingRequirements.push("Pass all quizzes");
      }

      if (err?.incomplete_assignments?.length) {
        missingRequirements.push("Complete and pass all assignments");
      }

      setError(
        missingRequirements.length
          ? `${detail} Requirements: ${missingRequirements.join(", ")}.`
          : detail,
      );

      if (hasRequirements) {
        await loadRequirementDetails(enrollmentId, err);
      }
    } finally {
      setGeneratingId(null);
    }
  };

  const handleViewPDF = async (certificate) => {
    const previewWindow = window.open("", "_blank");

    if (!previewWindow) {
      setError("Please allow pop-ups to preview your certificate.");
      return;
    }

    try {
      setViewingId(certificate.id);
      setError("");

      const blob = await viewCertificatePDF(certificate.id);
      const pdfUrl = URL.createObjectURL(blob);

      previewWindow.location.href = pdfUrl;

      window.setTimeout(() => URL.revokeObjectURL(pdfUrl), 60000);
    } catch (err) {
      previewWindow.close();
      setError(getErrorMessage(err));
    } finally {
      setViewingId(null);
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
      setError(getErrorMessage(err));
    } finally {
      setDownloadingId(null);
    }
  };

  const handleRefresh = () => {
    setSuccess("");
    setError("");

    setRequirementDetails({
      enrollmentId: null,
      lessons: [],
      quizzes: [],
      assignments: [],
    });

    loadData(true);
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case "approved":
      case "issued":
        return <CheckCircle size={14} />;

      case "generated":
      case "pending":
        return <Clock size={14} />;

      case "rejected":
        return <AlertCircle size={14} />;

      default:
        return null;
    }
  };

  const getStatusLabel = (status) => {
    const labels = {
      generated: "Awaiting Approval",
      pending: "Pending",
      approved: "Approved",
      issued: "Issued",
      rejected: "Rejected",
    };

    return labels[status] || status || "Unknown";
  };

  if (loading) {
    return (
      <section className="certificates-page">
        <p>Loading your certificates...</p>
      </section>
    );
  }

  return (
    <section className="certificates-page">
      <header className="certificates-header">
        <div>
          <p className="dashboard-eyebrow">YOUR ACHIEVEMENTS</p>
          <h1>My Certificates</h1>
          <p>Generate and access certificates for your completed courses.</p>
        </div>

        <button
          type="button"
          className="certificates-refresh"
          onClick={handleRefresh}
          disabled={refreshing}
        >
          <RefreshCw
            size={17}
            className={refreshing ? "certificates-spinning" : ""}
          />
          {refreshing ? "Refreshing..." : "Refresh"}
        </button>
      </header>

      {error && (
        <div className="certificates-message error" role="alert">
          <AlertCircle size={18} />
          <span>{error}</span>
        </div>
      )}

      {success && (
        <div className="certificates-message success" role="status">
          <CheckCircle size={18} />
          <span>{success}</span>
        </div>
      )}

      {/* INCOMPLETE REQUIREMENTS */}
      {(requirementDetails.lessons.length > 0 ||
        requirementDetails.quizzes.length > 0 ||
        requirementDetails.assignments.length > 0) && (
        <div className="certificate-requirements">
          <div className="certificate-requirements-header">
            <div>
              <p className="dashboard-eyebrow">COURSE PROGRESS</p>
              <h2>Course Completion Checklist</h2>
              <p>
                Complete the following requirements to unlock your certificate.
              </p>
            </div>

            <AlertCircle size={25} />
          </div>

          {requirementDetails.lessons.length > 0 && (
            <div className="certificate-requirement-group">
              <h3>
                <BookOpen size={18} />
                Lessons to complete ({requirementDetails.lessons.length})
              </h3>

              {requirementDetails.lessons.map((item) => (
                <div className="certificate-requirement-item" key={item.id}>
                  <Clock size={16} />
                  <div>
                    <strong>{item.title}</strong>
                    <span>{item.module}</span>
                  </div>
                </div>
              ))}
            </div>
          )}

          {requirementDetails.quizzes.length > 0 && (
            <div className="certificate-requirement-group">
              <h3>
                <GraduationCap size={18} />
                Quizzes to pass ({requirementDetails.quizzes.length})
              </h3>

              {requirementDetails.quizzes.map((item) => (
                <div className="certificate-requirement-item" key={item.id}>
                  <Clock size={16} />
                  <div>
                    <strong>{item.title}</strong>
                    <span>{item.module}</span>
                  </div>
                </div>
              ))}
            </div>
          )}

          {requirementDetails.assignments.length > 0 && (
            <div className="certificate-requirement-group">
              <h3>
                <ClipboardList size={18} />
                Assignments to complete and pass (
                {requirementDetails.assignments.length})
              </h3>

              {requirementDetails.assignments.map((item) => (
                <div className="certificate-requirement-item" key={item.id}>
                  <Clock size={16} />
                  <div>
                    <strong>{item.title}</strong>
                    <span>{item.status}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {enrollments.length === 0 ? (
        <div className="certificates-empty">
          <Award size={42} />
          <h3>No enrolled courses found</h3>
          <p>Enroll in a course to start working towards your certificates.</p>
        </div>
      ) : (
        <div className="certificates-grid">
          {enrollments.map((enrollment) => {
            const enrollmentId = enrollment.id;

            const course =
              typeof enrollment.course === "object" &&
              enrollment.course !== null
                ? enrollment.course
                : null;

            const certificate = getCertificate(enrollmentId);
            const status = certificate?.status;

            const canAccessPDF =
              certificate && ["approved", "issued"].includes(status);

            return (
              <article className="certificate-card" key={enrollmentId}>
                <div className="certificate-card-icon">
                  <Award size={27} />
                </div>

                <h3>
                  {course?.title ||
                    enrollment.course_title ||
                    "Enrolled Course"}
                </h3>

                <p className="certificate-course-description">
                  {course?.description ||
                    "Complete your course requirements to earn this certificate."}
                </p>

                {certificate ? (
                  <>
                    <span
                      className={`certificate-status ${status || "unknown"}`}
                    >
                      {getStatusIcon(status)}
                      {getStatusLabel(status)}
                    </span>

                    <p className="certificate-number">
                      Certificate No: {certificate.certificate_number}
                    </p>

                    {status === "generated" && (
                      <p className="certificate-note">
                        Your certificate has been generated and is waiting for
                        mentor approval. You can access it after approval.
                      </p>
                    )}

                    {status === "pending" && (
                      <p className="certificate-note">
                        Your certificate is pending processing.
                      </p>
                    )}

                    {status === "approved" && (
                      <p className="certificate-note">
                        Your certificate has been approved. You can now view and
                        download it.
                      </p>
                    )}

                    {status === "issued" && (
                      <p className="certificate-note">
                        Your certificate has been issued successfully.
                      </p>
                    )}

                    {status === "rejected" && (
                      <div className="certificate-rejection-reason">
                        <strong>
                          <AlertCircle size={16} />
                          Mentor's feedback
                        </strong>

                        <p>
                          {certificate.rejection_reason ||
                            "No rejection reason was provided."}
                        </p>

                        <p className="certificate-note">
                          Please review the feedback. Once the issue is
                          addressed, you can resubmit your certificate for
                          another review.
                        </p>

                        <button
                          type="button"
                          className="certificate-generate"
                          onClick={() => handleGenerate(enrollmentId)}
                          disabled={generatingId !== null}
                        >
                          <FileCheck size={17} />
                          {generatingId === enrollmentId
                            ? "Resubmitting..."
                            : "Resubmit Certificate"}
                        </button>
                      </div>
                    )}

                    {canAccessPDF && (
                      <div className="certificate-actions">
                        <button
                          type="button"
                          className="certificate-download"
                          onClick={() => handleViewPDF(certificate)}
                          disabled={viewingId === certificate.id}
                        >
                          <Eye size={17} />
                          {viewingId === certificate.id
                            ? "Opening..."
                            : "View Certificate"}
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
                            : "Download PDF"}
                        </button>
                      </div>
                    )}
                  </>
                ) : (
                  <button
                    type="button"
                    className="certificate-generate"
                    onClick={() => handleGenerate(enrollmentId)}
                    disabled={generatingId !== null}
                  >
                    <FileCheck size={17} />
                    {generatingId === enrollmentId
                      ? "Generating..."
                      : "Get Certificate"}
                  </button>
                )}
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}

export default Certificates;
