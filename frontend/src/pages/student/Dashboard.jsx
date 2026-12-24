import { useEffect, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";

import {
  BookOpen,
  Bell,
  Award,
  UserRound,
  LogOut,
  ClipboardList,
  ArrowLeft,
  Upload,
  FileText,
  CalendarDays,
  CheckCircle,
  Clock,
} from "lucide-react";

import { getCourses } from "../../services/modules/courses.service";
import { getMyEnrollments } from "../../services/modules/enrollment.service";
import { getStudentAssignments } from "../../services/modules/assignments.service";

import Certificates from "./Certificates";

import {
  getMySubmissions,
  submitAssignment,
} from "../../services/modules/submissions.service";

import "./Dashboard.css";

const getList = (data) => (Array.isArray(data) ? data : data?.results || []);

function getErrorMessage(error) {
  if (typeof error === "string") return error;

  if (error?.detail) return error.detail;

  if (error?.non_field_errors) {
    return error.non_field_errors.join(" ");
  }

  if (error?.assignment) {
    return Array.isArray(error.assignment)
      ? error.assignment.join(" ")
      : error.assignment;
  }

  if (error?.text_answer) {
    return Array.isArray(error.text_answer)
      ? error.text_answer.join(" ")
      : error.text_answer;
  }

  if (error?.file) {
    return Array.isArray(error.file) ? error.file.join(" ") : error.file;
  }

  return "Something went wrong. Please try again.";
}

function Dashboard() {
  const navigate = useNavigate();
  const location = useLocation();

  const storedUser = JSON.parse(localStorage.getItem("user") || "{}");
  const user = storedUser.user || storedUser;

  const [activeSection, setActiveSection] = useState("overview");

  const [courses, setCourses] = useState([]);
  const [myEnrollments, setMyEnrollments] = useState([]);
  const [assignments, setAssignments] = useState([]);
  const [submissions, setSubmissions] = useState([]);

  const [loading, setLoading] = useState(true);
  const [enrollmentLoading, setEnrollmentLoading] = useState(false);
  const [assignmentLoading, setAssignmentLoading] = useState(false);

  const [error, setError] = useState("");
  const [enrollmentError, setEnrollmentError] = useState("");
  const [assignmentError, setAssignmentError] = useState("");

  // Assignment submission states
  const [selectedAssignment, setSelectedAssignment] = useState(null);
  const [textAnswer, setTextAnswer] = useState("");
  const [selectedFile, setSelectedFile] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [submissionError, setSubmissionError] = useState("");
  const [submissionSuccess, setSubmissionSuccess] = useState("");

  // Load available courses.
  useEffect(() => {
    async function fetchCourses() {
      try {
        setLoading(true);
        setError("");

        const data = await getCourses();
        setCourses(getList(data));
      } catch (err) {
        console.error("Course fetching error:", err);
        setError("Unable to load courses. Please try again.");
      } finally {
        setLoading(false);
      }
    }

    fetchCourses();
  }, []);

  // Load enrolled courses.
  useEffect(() => {
    if (activeSection !== "my-courses") return;

    let isMounted = true;

    async function fetchMyCourses() {
      try {
        setEnrollmentLoading(true);
        setEnrollmentError("");

        const data = await getMyEnrollments();
        const enrollmentList = getList(data);

        if (isMounted) {
          setMyEnrollments(
            enrollmentList.filter(
              (enrollment) =>
                enrollment.is_active !== false &&
                enrollment.status !== "dropped",
            ),
          );
        }
      } catch (err) {
        console.error("Failed to load enrolled courses:", err);

        if (isMounted) {
          setEnrollmentError("Unable to load your courses. Please try again.");
        }
      } finally {
        if (isMounted) {
          setEnrollmentLoading(false);
        }
      }
    }

    fetchMyCourses();

    return () => {
      isMounted = false;
    };
  }, [activeSection]);

  // Load assignments and submissions.
  useEffect(() => {
    if (activeSection !== "assignments") return;

    let isMounted = true;

    async function fetchAssignmentData() {
      try {
        setAssignmentLoading(true);
        setAssignmentError("");

        const [assignmentData, submissionData] = await Promise.all([
          getStudentAssignments(),
          getMySubmissions(),
        ]);

        if (isMounted) {
          setAssignments(getList(assignmentData));
          setSubmissions(getList(submissionData));
        }
      } catch (err) {
        console.error("Failed to load assignment data:", err);

        if (isMounted) {
          setAssignmentError("Unable to load assignments. Please try again.");
        }
      } finally {
        if (isMounted) {
          setAssignmentLoading(false);
        }
      }
    }

    fetchAssignmentData();

    return () => {
      isMounted = false;
    };
  }, [activeSection]);

  // Handle navigation state.
  useEffect(() => {
    const requestedSection = location.state?.activeSection;

    if (requestedSection === "courses") {
      setActiveSection("my-courses");
    } else if (
      requestedSection === "overview" ||
      requestedSection === "assignments"
    ) {
      setActiveSection(requestedSection);
    }
  }, [location.state]);

  const handleLogout = () => {
    localStorage.removeItem("user");
    localStorage.removeItem("access");
    localStorage.removeItem("refresh");

    navigate("/login", { replace: true });
  };

  const openCourse = (enrollment) => {
    const course = enrollment.course;

    const courseId = typeof course === "object" ? course?.id : course;

    if (!courseId) {
      console.error("Course ID is missing:", enrollment);
      return;
    }

    navigate(`/courses/${courseId}`, {
      state: { from: "my-courses" },
    });
  };

  const formatDueDate = (dueDate) => {
    if (!dueDate) return "No due date";

    const date = new Date(dueDate);

    if (Number.isNaN(date.getTime())) {
      return "Date unavailable";
    }

    return date.toLocaleString("en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  const formatDate = (dateValue) => {
    if (!dateValue) return "Not available";

    const date = new Date(dateValue);

    if (Number.isNaN(date.getTime())) {
      return "Not available";
    }

    return date.toLocaleString("en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  // Find the logged-in student's submission for an assignment.
  const getAssignmentSubmission = (assignmentId) => {
    return submissions.find(
      (submission) =>
        String(
          typeof submission.assignment === "object"
            ? submission.assignment?.id
            : submission.assignment,
        ) === String(assignmentId),
    );
  };

  // Open assignment details.
  const openAssignment = (assignment) => {
    const existingSubmission = getAssignmentSubmission(assignment.id);

    setSelectedAssignment(assignment);
    setTextAnswer(existingSubmission?.text_answer || "");
    setSelectedFile(null);
    setSubmissionError("");
    setSubmissionSuccess("");
  };

  // Return to assignment list.
  const closeAssignment = () => {
    setSelectedAssignment(null);
    setTextAnswer("");
    setSelectedFile(null);
    setSubmissionError("");
    setSubmissionSuccess("");
  };

  // Submit an assignment or resubmit when permitted.
  const handleSubmitAssignment = async (event) => {
    event.preventDefault();

    if (!selectedAssignment) return;

    const existingSubmission = getAssignmentSubmission(selectedAssignment.id);

    const canResubmit =
      existingSubmission?.status === "resubmission_requested" &&
      selectedAssignment.allow_resubmission === true;

    if (existingSubmission && !canResubmit) {
      setSubmissionError("You have already submitted this assignment.");
      return;
    }

    if (!textAnswer.trim() && !selectedFile) {
      setSubmissionError("Please write an answer or upload a file.");
      return;
    }

    try {
      setSubmitting(true);
      setSubmissionError("");
      setSubmissionSuccess("");

      const response = await submitAssignment({
        assignmentId: selectedAssignment.id,
        textAnswer,
        file: selectedFile,
      });

      setSubmissions((previous) => {
        const updated = previous.filter((item) => item.id !== response.id);

        return [...updated, response];
      });

      setTextAnswer(response.text_answer || "");
      setSelectedFile(null);

      setSubmissionSuccess(
        canResubmit
          ? "Your assignment has been resubmitted successfully."
          : "Your assignment has been submitted successfully.",
      );
    } catch (err) {
      console.error("Assignment submission error:", err);
      setSubmissionError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const renderSubmissionStatus = (submission) => {
    if (!submission) {
      return (
        <span className="assignment-status assignment-status-pending">
          <Clock size={14} />
          Not submitted
        </span>
      );
    }

    const status = submission.status;

    const labels = {
      submitted: "Submitted",
      reviewed: "Reviewed",
      graded: "Graded",
      resubmission_requested: "Resubmission requested",
    };

    return (
      <span className={`assignment-status assignment-status-${status}`}>
        {status === "graded" || status === "reviewed" ? (
          <CheckCircle size={14} />
        ) : (
          <Clock size={14} />
        )}
        {labels[status] || status}
      </span>
    );
  };

  return (
    <main className="dashboard-page">
      {/* SIDEBAR */}
      <aside className="dashboard-sidebar">
        <Link to="/" className="dashboard-brand">
          RaushByte <strong>Learn</strong>
        </Link>

        <nav className="dashboard-nav">
          <a
            href="#overview"
            className={activeSection === "overview" ? "active" : ""}
            onClick={(event) => {
              event.preventDefault();
              setActiveSection("overview");
              closeAssignment();
            }}
          >
            <BookOpen size={19} />
            Overview
          </a>

          <a
            href="#my-courses"
            className={activeSection === "my-courses" ? "active" : ""}
            onClick={(event) => {
              event.preventDefault();
              setActiveSection("my-courses");
              closeAssignment();
            }}
          >
            <BookOpen size={19} />
            My Courses
          </a>

          <a
            href="#assignments"
            className={activeSection === "assignments" ? "active" : ""}
            onClick={(event) => {
              event.preventDefault();
              setActiveSection("assignments");
              closeAssignment();
            }}
          >
            <ClipboardList size={19} />
            Assignments
          </a>

          <NavLink
            to="/explore-courses"
            className={({ isActive }) => (isActive ? "active" : "")}
          >
            <BookOpen size={19} />
            Explore Courses
          </NavLink>

          <a
            href="#certificates"
            className={activeSection === "certificates" ? "active" : ""}
            onClick={(event) => {
              event.preventDefault();
              setActiveSection("certificates");
              closeAssignment();
            }}
          >
            <Award size={19} />
            Certificates
          </a>

          <a href="#profile" onClick={(event) => event.preventDefault()}>
            <UserRound size={19} />
            My Profile
          </a>
        </nav>

        <button className="dashboard-logout" onClick={handleLogout}>
          <LogOut size={19} />
          Log out
        </button>
      </aside>

      {/* MAIN CONTENT */}
      <section className="dashboard-main">
        {/* OVERVIEW */}
        {activeSection === "overview" && (
          <>
            <header className="dashboard-header">
              <div>
                <p className="dashboard-eyebrow">STUDENT SPACE</p>

                <h1>
                  Welcome back, {user.first_name || user.username || "Learner"}!
                </h1>

                <p>Ready to continue your learning journey?</p>
              </div>

              <button
                className="dashboard-notifications"
                aria-label="Notifications"
              >
                <Bell size={21} />
              </button>
            </header>

            <section className="dashboard-welcome">
              <div>
                <span>YOUR LEARNING JOURNEY</span>

                <h2>Learn something new today.</h2>

                <p>
                  Explore courses, develop your skills, and keep moving forward.
                </p>

                <Link to="/explore-courses" className="dashboard-cta">
                  Explore learning
                </Link>
              </div>

              <BookOpen size={90} strokeWidth={1.2} />
            </section>

            <section className="dashboard-stats">
              <article>
                <BookOpen size={24} />
                <h3>{courses.length}</h3>
                <p>Available courses</p>
              </article>

              <article>
                <Award size={24} />
                <h3>0</h3>
                <p>Certificates earned</p>
              </article>

              <article>
                <UserRound size={24} />
                <h3>{user.role || "Student"}</h3>
                <p>Account role</p>
              </article>
            </section>

            <section className="dashboard-courses">
              <div>
                <h2>Available Courses</h2>
                <p>Explore courses and start learning.</p>
              </div>

              {loading ? (
                <div className="dashboard-empty">
                  <p>Loading courses...</p>
                </div>
              ) : error ? (
                <div className="dashboard-empty">
                  <p>{error}</p>

                  <button onClick={() => window.location.reload()}>
                    Try again
                  </button>
                </div>
              ) : courses.length === 0 ? (
                <div className="dashboard-empty">
                  <BookOpen size={34} />
                  <h3>No courses available</h3>
                  <p>New courses will appear here when they are published.</p>
                </div>
              ) : (
                <div className="dashboard-course-list">
                  {courses.slice(0, 3).map((course) => (
                    <article
                      className="dashboard-course-card"
                      key={course.id || course._id}
                    >
                      <BookOpen size={28} />

                      <h3>
                        {course.title || course.name || "Untitled Course"}
                      </h3>

                      <p>
                        {course.description ||
                          "Explore this course and start learning."}
                      </p>

                      <button
                        className="dashboard-cta"
                        onClick={() =>
                          navigate(`/courses/${course.id || course._id}`, {
                            state: { from: "explore" },
                          })
                        }
                      >
                        View Course
                      </button>
                    </article>
                  ))}
                </div>
              )}

              {courses.length > 3 && (
                <Link to="/explore-courses" className="dashboard-cta">
                  View All Courses
                </Link>
              )}
            </section>
          </>
        )}

        {/* MY COURSES */}
        {activeSection === "my-courses" && (
          <section className="dashboard-courses" id="my-courses">
            <header className="dashboard-header">
              <div>
                <p className="dashboard-eyebrow">YOUR LEARNING</p>
                <h1>My Courses</h1>
                <p>Continue learning from the courses you have enrolled in.</p>
              </div>
            </header>

            {enrollmentLoading ? (
              <div className="dashboard-empty">
                <p>Loading your courses...</p>
              </div>
            ) : enrollmentError ? (
              <div className="dashboard-empty">
                <p>{enrollmentError}</p>
              </div>
            ) : myEnrollments.length === 0 ? (
              <div className="dashboard-empty">
                <BookOpen size={34} />
                <h3>No enrolled courses yet</h3>
                <p>
                  Explore available courses and enroll to start your learning
                  journey.
                </p>

                <Link to="/explore-courses" className="dashboard-cta">
                  Explore Courses
                </Link>
              </div>
            ) : (
              <div className="my-courses-grid">
                {myEnrollments.map((enrollment, index) => {
                  const course =
                    enrollment.course && typeof enrollment.course === "object"
                      ? enrollment.course
                      : null;

                  const courseId = course?.id ?? enrollment.course;

                  return (
                    <article
                      className="dashboard-course-card"
                      key={enrollment.id || courseId || index}
                    >
                      <BookOpen size={28} />

                      <h3>{course?.title || "Enrolled Course"}</h3>

                      <p>
                        {course?.description ||
                          "Continue learning in this course."}
                      </p>

                      <p>Status: {enrollment.status || "Enrolled"}</p>

                      <button
                        type="button"
                        className="dashboard-cta"
                        onClick={() => openCourse(enrollment)}
                      >
                        Continue Learning
                      </button>
                    </article>
                  );
                })}
              </div>
            )}
          </section>
        )}

        {/* ASSIGNMENTS */}
        {activeSection === "assignments" && (
          <section className="dashboard-courses" id="assignments">
            {!selectedAssignment ? (
              <>
                <header className="dashboard-header">
                  <div>
                    <p className="dashboard-eyebrow">YOUR LEARNING</p>
                    <h1>Assignments</h1>
                    <p>
                      View and manage assignments from your enrolled courses.
                    </p>
                  </div>
                </header>

                {assignmentLoading ? (
                  <div className="dashboard-empty">
                    <p>Loading assignments...</p>
                  </div>
                ) : assignmentError ? (
                  <div className="dashboard-empty">
                    <ClipboardList size={34} />
                    <p>{assignmentError}</p>
                  </div>
                ) : assignments.length === 0 ? (
                  <div className="dashboard-empty">
                    <ClipboardList size={34} />
                    <h3>No assignments available</h3>
                    <p>
                      Assignments from your enrolled courses will appear here
                      when they are published.
                    </p>
                  </div>
                ) : (
                  <div className="my-courses-grid">
                    {assignments.map((assignment) => {
                      const submission = getAssignmentSubmission(assignment.id);

                      return (
                        <article
                          className="dashboard-course-card"
                          key={assignment.id}
                        >
                          <ClipboardList size={28} />

                          <h3>{assignment.title}</h3>

                          <p>
                            Course:{" "}
                            {assignment.course?.title || "Course unavailable"}
                          </p>

                          {assignment.module?.title && (
                            <p>Module: {assignment.module.title}</p>
                          )}

                          <p>Due date: {formatDueDate(assignment.due_date)}</p>

                          <p>Total marks: {assignment.total_marks}</p>

                          <p>Passing marks: {assignment.passing_marks}</p>

                          <div className="assignment-card-status">
                            {renderSubmissionStatus(submission)}
                          </div>

                          <button
                            type="button"
                            className="dashboard-cta assignment-view-button"
                            onClick={() => openAssignment(assignment)}
                          >
                            View Assignment
                          </button>
                        </article>
                      );
                    })}
                  </div>
                )}
              </>
            ) : (
              /* ASSIGNMENT DETAILS AND SUBMISSION FORM */
              <div className="assignment-detail">
                <button
                  type="button"
                  className="assignment-back-button"
                  onClick={closeAssignment}
                >
                  <ArrowLeft size={17} />
                  Back to assignments
                </button>

                <header className="dashboard-header">
                  <div>
                    <p className="dashboard-eyebrow">ASSIGNMENT DETAILS</p>
                    <h1>{selectedAssignment.title}</h1>
                    <p>
                      {selectedAssignment.course?.title || "Course unavailable"}
                    </p>
                  </div>
                </header>

                <div className="assignment-information">
                  <div className="assignment-information-item">
                    <CalendarDays size={19} />
                    <div>
                      <span>Due date</span>
                      <strong>
                        {formatDueDate(selectedAssignment.due_date)}
                      </strong>
                    </div>
                  </div>

                  <div className="assignment-information-item">
                    <Award size={19} />
                    <div>
                      <span>Total marks</span>
                      <strong>{selectedAssignment.total_marks}</strong>
                    </div>
                  </div>

                  <div className="assignment-information-item">
                    <CheckCircle size={19} />
                    <div>
                      <span>Passing marks</span>
                      <strong>{selectedAssignment.passing_marks}</strong>
                    </div>
                  </div>
                </div>

                <div className="assignment-description">
                  <h2>Assignment description</h2>

                  <p>
                    {selectedAssignment.description ||
                      "No description provided for this assignment."}
                  </p>

                  {selectedAssignment.module?.title && (
                    <p>
                      <strong>Module:</strong> {selectedAssignment.module.title}
                    </p>
                  )}

                  {selectedAssignment.mentor?.name && (
                    <p>
                      <strong>Created by:</strong>{" "}
                      {selectedAssignment.mentor.name}
                    </p>
                  )}
                </div>

                {(() => {
                  const submission = getAssignmentSubmission(
                    selectedAssignment.id,
                  );

                  const canResubmit =
                    submission?.status === "resubmission_requested" &&
                    selectedAssignment.allow_resubmission === true;

                  const alreadySubmitted = Boolean(submission) && !canResubmit;

                  return (
                    <>
                      {submission && (
                        <div className="assignment-submission-summary">
                          <h2>Your submission</h2>

                          {renderSubmissionStatus(submission)}

                          <p>
                            <strong>Submitted:</strong>{" "}
                            {formatDate(submission.submitted_at)}
                          </p>

                          {submission.file && (
                            <p>
                              <FileText size={15} />
                              <a
                                href={submission.file}
                                target="_blank"
                                rel="noreferrer"
                              >
                                View submitted file
                              </a>
                            </p>
                          )}

                          {submission.marks_obtained !== null &&
                            submission.marks_obtained !== undefined && (
                              <p>
                                <strong>Marks obtained:</strong>{" "}
                                {submission.marks_obtained} /{" "}
                                {selectedAssignment.total_marks}
                              </p>
                            )}

                          {submission.feedback && (
                            <div className="assignment-feedback">
                              <strong>Mentor feedback</strong>
                              <p>{submission.feedback}</p>
                            </div>
                          )}
                        </div>
                      )}

                      {alreadySubmitted ? (
                        <div className="assignment-submission-locked">
                          <CheckCircle size={24} />
                          <div>
                            <h3>Assignment submitted</h3>
                            <p>
                              Your submission has been recorded. You can make
                              another submission if your mentor requests it and
                              resubmission is enabled.
                            </p>
                          </div>
                        </div>
                      ) : (
                        <form
                          className="assignment-submit-form"
                          onSubmit={handleSubmitAssignment}
                        >
                          <h2>
                            {canResubmit
                              ? "Resubmit assignment"
                              : "Submit your assignment"}
                          </h2>

                          <p>
                            You can submit a written answer, upload a file, or
                            provide both.
                          </p>

                          <label htmlFor="assignment-answer">Your answer</label>

                          <textarea
                            id="assignment-answer"
                            rows={7}
                            placeholder="Write your assignment answer here..."
                            value={textAnswer}
                            onChange={(event) =>
                              setTextAnswer(event.target.value)
                            }
                          />

                          <label
                            htmlFor="assignment-file"
                            className="assignment-file-label"
                          >
                            <Upload size={19} />
                            Upload your assignment file
                          </label>

                          <input
                            id="assignment-file"
                            type="file"
                            onChange={(event) =>
                              setSelectedFile(event.target.files?.[0] || null)
                            }
                          />

                          {selectedFile && (
                            <p className="assignment-selected-file">
                              <FileText size={16} />
                              {selectedFile.name}
                              <button
                                type="button"
                                onClick={() => {
                                  setSelectedFile(null);
                                  const input =
                                    document.getElementById("assignment-file");
                                  if (input) input.value = "";
                                }}
                              >
                                Remove
                              </button>
                            </p>
                          )}

                          {submissionError && (
                            <div className="assignment-message assignment-message-error">
                              {submissionError}
                            </div>
                          )}

                          {submissionSuccess && (
                            <div className="assignment-message assignment-message-success">
                              {submissionSuccess}
                            </div>
                          )}

                          <button
                            type="submit"
                            className="dashboard-cta assignment-submit-button"
                            disabled={submitting}
                          >
                            {submitting
                              ? "Submitting..."
                              : canResubmit
                                ? "Resubmit Assignment"
                                : "Submit Assignment"}
                          </button>
                        </form>
                      )}
                    </>
                  );
                })()}
              </div>
            )}
          </section>
        )}
        {/* CERTIFICATES */}
        {activeSection === "certificates" && <Certificates />}
      </section>
    </main>
  );
}

export default Dashboard;
