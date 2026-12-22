import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  getMentorSubmission,
  gradeMentorSubmission,
} from "../../services/modules/mentor.service";
import "./SubmissionDetails.css";

function SubmissionDetails() {
  const { assignmentId, submissionId } = useParams();
  const navigate = useNavigate();

  const [submission, setSubmission] = useState(null);
  const [marks, setMarks] = useState("");
  const [feedback, setFeedback] = useState("");
  const [loading, setLoading] = useState(true);
  const [grading, setGrading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    const fetchSubmission = async () => {
      try {
        setLoading(true);
        setError("");

        const data = await getMentorSubmission(assignmentId, submissionId);

        setSubmission(data);
        setMarks(data.marks_obtained ?? "");
        setFeedback(data.feedback ?? "");
      } catch (err) {
        console.error("Failed to fetch submission:", err);
        setError("Unable to load submission details.");
      } finally {
        setLoading(false);
      }
    };

    fetchSubmission();
  }, [assignmentId, submissionId]);

  const handleGradeSubmission = async (event) => {
    event.preventDefault();

    if (marks === "" || Number(marks) < 0) {
      setError("Please enter valid marks.");
      return;
    }

    try {
      setGrading(true);
      setError("");
      setSuccess("");

      await gradeMentorSubmission(assignmentId, submissionId, {
        marks_obtained: Number(marks),
        feedback,
        status: "graded",
      });

      setSuccess("Submission graded successfully.");
      setSubmission((previous) => ({
        ...previous,
        marks_obtained: Number(marks),
        feedback,
        status: "graded",
        is_graded: true,
      }));
    } catch (err) {
      console.error("Failed to grade submission:", err);
      setError(
        err?.detail ||
          err?.message ||
          "Unable to grade this submission. Please check the marks and try again.",
      );
    } finally {
      setGrading(false);
    }
  };

  if (loading) {
    return (
      <div className="submission-details-page">
        <p className="submission-loading">Loading submission details...</p>
      </div>
    );
  }

  if (!submission) {
    return (
      <div className="submission-details-page">
        <p className="submission-error">{error}</p>
        <button
          className="submission-back-button"
          onClick={() => navigate("/mentor-dashboard")}
        >
          Back to Dashboard
        </button>
      </div>
    );
  }

  return (
    <main className="submission-details-page">
      <div className="submission-details-container">
        <button
          className="submission-back-button"
          onClick={() => navigate("/mentor-dashboard")}
        >
          ← Back to Dashboard
        </button>

        <header className="submission-header">
          <div>
            <p className="submission-eyebrow">ASSIGNMENT EVALUATION</p>
            <h1>{submission.assignment_title || "Student Submission"}</h1>
            <p>Review the student's work and provide marks and feedback.</p>
          </div>

          <span
            className={`submission-status ${
              submission.is_graded ? "graded" : "pending"
            }`}
          >
            {submission.is_graded ? "Graded" : "Pending Evaluation"}
          </span>
        </header>

        {error && <div className="submission-alert error">{error}</div>}
        {success && <div className="submission-alert success">{success}</div>}

        <section className="submission-panel">
          <h2>Student Information</h2>

          <div className="submission-info-grid">
            <div>
              <span>Student Name</span>
              <strong>{submission.student?.name || "Not available"}</strong>
            </div>

            <div>
              <span>Email</span>
              <strong>{submission.student?.email || "Not available"}</strong>
            </div>

            <div>
              <span>Submission Date</span>
              <strong>
                {submission.submitted_at
                  ? new Date(submission.submitted_at).toLocaleString()
                  : "Not available"}
              </strong>
            </div>
          </div>
        </section>

        <section className="submission-panel">
          <h2>Submitted Work</h2>

          <div className="submission-answer">
            {submission.text_answer?.trim()
              ? submission.text_answer
              : "No text answer provided."}
          </div>

          {submission.file && (
            <div className="submission-file">
              <span>Attached File</span>
              <a
                href={submission.file}
                target="_blank"
                rel="noopener noreferrer"
              >
                View / Download Submitted File ↗
              </a>
            </div>
          )}
        </section>

        <section className="submission-panel">
          <h2>Evaluation</h2>

          <form onSubmit={handleGradeSubmission}>
            <div className="submission-form-group">
              <label htmlFor="marks">Marks Obtained</label>
              <input
                id="marks"
                type="number"
                min="0"
                step="any"
                value={marks}
                onChange={(event) => setMarks(event.target.value)}
                placeholder="Enter marks"
                required
              />
            </div>

            <div className="submission-form-group">
              <label htmlFor="feedback">Feedback</label>
              <textarea
                id="feedback"
                rows="5"
                value={feedback}
                onChange={(event) => setFeedback(event.target.value)}
                placeholder="Write your feedback for the student..."
              />
            </div>

            <button
              type="submit"
              className="submission-grade-button"
              disabled={grading}
            >
              {grading ? "Submitting..." : "Submit Grade"}
            </button>
          </form>
        </section>
      </div>
    </main>
  );
}

export default SubmissionDetails;
