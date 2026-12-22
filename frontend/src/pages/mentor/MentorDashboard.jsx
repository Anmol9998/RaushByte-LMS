import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import {
  LayoutDashboard,
  BookOpen,
  ClipboardList,
  Users,
  LogOut,
  Bell,
  Search,
  GraduationCap,
  Clock,
  ArrowUpRight,
  CalendarDays,
  Settings,
  Plus,
  X,
  Trash2,
} from "lucide-react";

import { useAuth } from "../../context/AuthContext";
import "./MentorDashboard.css";
import {
  getMentorCourses,
  getMentorAssignments,
  getMentorPendingEvaluations,
  createMentorAssignment,
  deleteMentorAssignment,
  publishMentorAssignment,
} from "../../services/modules/mentor.service";

function MentorDashboard() {
  const [activeSection, setActiveSection] = useState("overview");
  const [courses, setCourses] = useState([]);
  const [coursesLoading, setCoursesLoading] = useState(false);
  const [coursesError, setCoursesError] = useState("");
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [assignments, setAssignments] = useState([]);
  const [pendingEvaluations, setPendingEvaluations] = useState([]);
  const [assignmentsLoading, setAssignmentsLoading] = useState(false);
  const [assignmentsError, setAssignmentsError] = useState("");
  const [showAssignmentForm, setShowAssignmentForm] = useState(false);
  const [creatingAssignment, setCreatingAssignment] = useState(false);
  const [createAssignmentError, setCreateAssignmentError] = useState("");
  const [deletingAssignmentId, setDeletingAssignmentId] = useState(null);
  const [deleteAssignmentError, setDeleteAssignmentError] = useState("");
  const [publishingAssignmentId, setPublishingAssignmentId] = useState(null);

  const [assignmentForm, setAssignmentForm] = useState({
    title: "",
    description: "",
    course: "",
    total_marks: 100,
    passing_marks: 50,
    due_date: "",
    allow_resubmission: true,
  });

  const menuItems = [
    { id: "overview", label: "Overview", icon: LayoutDashboard },
    { id: "courses", label: "My Courses", icon: BookOpen },
    { id: "assignments", label: "Assignments", icon: ClipboardList },
    { id: "students", label: "Students", icon: Users },
  ];

  const stats = [
    {
      label: "Assigned Courses",
      value: "—",
      icon: BookOpen,
      color: "blue",
    },
    {
      label: "Total Students",
      value: "—",
      icon: Users,
      color: "orange",
    },
    {
      label: "Pending Reviews",
      value: "—",
      icon: ClipboardList,
      color: "purple",
    },
    {
      label: "Completed Reviews",
      value: "—",
      icon: GraduationCap,
      color: "green",
    },
  ];

  const sectionTitles = {
    overview: "Overview",
    courses: "My Courses",
    assignments: "Assignments",
    students: "Students",
  };

  const handleLogout = () => {
    logout();
    navigate("/login", { replace: true });
  };

  const firstName = user?.first_name || user?.username || "Mentor";
  useEffect(() => {
    if (activeSection !== "courses") return;

    const fetchCourses = async () => {
      try {
        setCoursesLoading(true);
        setCoursesError("");

        const data = await getMentorCourses();

        setCourses(Array.isArray(data) ? data : data.results || []);
      } catch (error) {
        console.error("Failed to fetch mentor courses:", error);

        setCoursesError(
          error?.detail ||
            error?.message ||
            "Unable to load your assigned courses.",
        );
      } finally {
        setCoursesLoading(false);
      }
    };

    fetchCourses();
  }, [activeSection]);

  useEffect(() => {
    if (activeSection !== "assignments") return;

    const fetchAssignments = async () => {
      try {
        setAssignmentsLoading(true);
        setAssignmentsError("");

        const [assignmentData, pendingData, courseData] = await Promise.all([
          getMentorAssignments(),
          getMentorPendingEvaluations(),
          getMentorCourses(),
        ]);

        setAssignments(
          Array.isArray(assignmentData)
            ? assignmentData
            : assignmentData.results || [],
        );

        setPendingEvaluations(
          Array.isArray(pendingData) ? pendingData : pendingData.results || [],
        );
        setCourses(
          Array.isArray(courseData) ? courseData : courseData.results || [],
        );
      } catch (error) {
        console.error("Failed to fetch mentor assignments:", error);

        setAssignmentsError(
          error?.detail || error?.message || "Unable to load assignments.",
        );
      } finally {
        setAssignmentsLoading(false);
      }
    };

    fetchAssignments();
  }, [activeSection]);

  const handleAssignmentInput = (event) => {
    const { name, value, type, checked } = event.target;
    setAssignmentForm((current) => ({
      ...current,
      [name]: type === "checkbox" ? checked : value,
    }));
  };

  const handleCreateAssignment = async (event, status) => {
    event.preventDefault();
    setCreateAssignmentError("");

    if (!assignmentForm.course) {
      setCreateAssignmentError("Please select a course.");
      return;
    }

    if (
      Number(assignmentForm.passing_marks) > Number(assignmentForm.total_marks)
    ) {
      setCreateAssignmentError("Passing marks cannot exceed total marks.");
      return;
    }

    try {
      setCreatingAssignment(true);
      await createMentorAssignment({
        ...assignmentForm,
        course: assignmentForm.course,
        total_marks: Number(assignmentForm.total_marks),
        passing_marks: Number(assignmentForm.passing_marks),
        due_date: assignmentForm.due_date
          ? new Date(assignmentForm.due_date).toISOString()
          : null,
        status,
      });

      const [assignmentData, pendingData] = await Promise.all([
        getMentorAssignments(),
        getMentorPendingEvaluations(),
      ]);
      setAssignments(
        Array.isArray(assignmentData)
          ? assignmentData
          : assignmentData.results || [],
      );
      setPendingEvaluations(
        Array.isArray(pendingData) ? pendingData : pendingData.results || [],
      );
      setAssignmentForm({
        title: "",
        description: "",
        course: "",
        total_marks: 100,
        passing_marks: 50,
        due_date: "",
        allow_resubmission: true,
      });
      setShowAssignmentForm(false);
    } catch (error) {
      console.error("Failed to create assignment:", error);
      const detail = error?.detail || error?.message || error;
      setCreateAssignmentError(
        typeof detail === "string" ? detail : JSON.stringify(detail),
      );
    } finally {
      setCreatingAssignment(false);
    }
  };

  const handleDeleteAssignment = async (assignment) => {
    const confirmed = window.confirm(
      `Are you sure you want to delete "${assignment.title}"?`,
    );

    if (!confirmed) return;

    try {
      setDeletingAssignmentId(assignment.id);
      setDeleteAssignmentError("");

      await deleteMentorAssignment(assignment.id);

      const assignmentData = await getMentorAssignments();

      setAssignments(
        Array.isArray(assignmentData)
          ? assignmentData
          : assignmentData.results || [],
      );
    } catch (error) {
      console.error("Failed to delete assignment:", error);

      setDeleteAssignmentError(
        error?.detail || error?.message || "Unable to delete assignment.",
      );
    } finally {
      setDeletingAssignmentId(null);
    }
  };

  const handlePublishAssignment = async (assignment) => {
    const confirmed = window.confirm(
      `Are you sure you want to publish "${assignment.title}"? Students will be able to see it.`,
    );

    if (!confirmed) return;

    try {
      setPublishingAssignmentId(assignment.id);
      setDeleteAssignmentError("");

      await publishMentorAssignment(assignment.id);

      const assignmentData = await getMentorAssignments();

      setAssignments(
        Array.isArray(assignmentData)
          ? assignmentData
          : assignmentData.results || [],
      );
    } catch (error) {
      console.error("Failed to publish assignment:", error);

      setDeleteAssignmentError(
        error?.detail || error?.message || "Unable to publish assignment.",
      );
    } finally {
      setPublishingAssignmentId(null);
    }
  };

  return (
    <div className="mentor-dashboard">
      {/* Sidebar */}
      <aside className="mentor-sidebar">
        <div className="mentor-logo">
          <a href="/mentor-dashboard">
            Raush<span>Byte</span>
          </a>
          <p>MENTOR PANEL</p>
        </div>

        <div className="mentor-sidebar-section">
          <p className="mentor-sidebar-heading">MAIN MENU</p>

          <nav className="mentor-nav">
            {menuItems.map((item) => {
              const Icon = item.icon;

              return (
                <button
                  key={item.id}
                  className={`mentor-nav-item ${
                    activeSection === item.id ? "active" : ""
                  }`}
                  onClick={() => setActiveSection(item.id)}
                >
                  <Icon size={19} />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>
        </div>

        <div className="mentor-sidebar-bottom">
          <button
            className="mentor-nav-item"
            onClick={() => alert("Settings coming soon.")}
          >
            <Settings size={19} />
            <span>Settings</span>
          </button>

          <button
            className="mentor-nav-item mentor-logout"
            onClick={handleLogout}
          >
            <LogOut size={19} />
            <span>Logout</span>
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="mentor-main">
        {/* Topbar */}
        <header className="mentor-topbar">
          <div className="mentor-breadcrumb">
            <span>Mentor</span>
            <span>/</span>
            <strong>{sectionTitles[activeSection]}</strong>
          </div>

          <div className="mentor-topbar-right">
            <div className="mentor-search">
              <Search size={17} />
              <input type="text" placeholder="Search..." aria-label="Search" />
            </div>

            <button
              className="mentor-icon-button"
              aria-label="Notifications"
              onClick={() => alert("Notifications coming soon.")}
            >
              <Bell size={19} />
            </button>

            <div className="mentor-profile">
              <div className="mentor-avatar">
                {firstName.charAt(0).toUpperCase()}
              </div>

              <div className="mentor-profile-info">
                <strong>{firstName}</strong>
                <span>Mentor</span>
              </div>
            </div>
          </div>
        </header>

        {/* Dashboard Content */}
        <div className="mentor-content">
          {activeSection === "overview" && (
            <>
              <div className="mentor-page-heading">
                <div>
                  <p className="mentor-eyebrow">MENTOR WORKSPACE</p>
                  <h1>Dashboard Overview</h1>
                  <p>
                    Welcome back, {firstName}! Here's your teaching workspace.
                  </p>
                </div>
              </div>

              {/* Welcome Banner */}
              <section className="mentor-hero">
                <div className="mentor-hero-content">
                  <span className="mentor-hero-label">RAUSHBYTE LEARN</span>

                  <h2>
                    Empower learners.
                    <span> Shape futures.</span>
                  </h2>

                  <p>
                    Manage your courses, guide students and keep track of their
                    learning progress from one place.
                  </p>

                  <button
                    className="mentor-hero-button"
                    onClick={() => setActiveSection("courses")}
                  >
                    View My Courses
                    <ArrowUpRight size={17} />
                  </button>
                </div>

                <div className="mentor-hero-artwork">
                  <div className="mentor-hero-circle">
                    <GraduationCap size={85} />
                  </div>
                </div>
              </section>

              {/* Statistics */}
              <section className="mentor-stats-section">
                <div className="mentor-section-heading">
                  <div>
                    <h2>Your Overview</h2>
                    <p>A quick look at your mentoring activities</p>
                  </div>
                </div>

                <div className="mentor-stats-grid">
                  {stats.map((stat) => {
                    const Icon = stat.icon;

                    return (
                      <div className="mentor-stat-card" key={stat.label}>
                        <div className="mentor-stat-top">
                          <div className={`mentor-stat-icon ${stat.color}`}>
                            <Icon size={21} />
                          </div>

                          <ArrowUpRight
                            size={17}
                            className="mentor-stat-arrow"
                          />
                        </div>

                        <h3>{stat.value}</h3>
                        <p>{stat.label}</p>
                        <span className="mentor-stat-note">
                          Awaiting live data
                        </span>
                      </div>
                    );
                  })}
                </div>
              </section>

              {/* Lower Dashboard */}
              <section className="mentor-lower-grid">
                <div className="mentor-panel">
                  <div className="mentor-panel-heading">
                    <div>
                      <h2>Quick Actions</h2>
                      <p>Access your main activities</p>
                    </div>
                  </div>

                  <div className="mentor-quick-actions">
                    <button
                      className="mentor-quick-action"
                      onClick={() => setActiveSection("courses")}
                    >
                      <div className="mentor-quick-icon">
                        <BookOpen size={20} />
                      </div>
                      <span>
                        <strong>My Courses</strong>
                        <small>View your assigned courses</small>
                      </span>
                      <ArrowUpRight size={17} />
                    </button>

                    <button
                      className="mentor-quick-action"
                      onClick={() => setActiveSection("assignments")}
                    >
                      <div className="mentor-quick-icon">
                        <ClipboardList size={20} />
                      </div>
                      <span>
                        <strong>Review Assignments</strong>
                        <small>Check student submissions</small>
                      </span>
                      <ArrowUpRight size={17} />
                    </button>

                    <button
                      className="mentor-quick-action"
                      onClick={() => setActiveSection("students")}
                    >
                      <div className="mentor-quick-icon">
                        <Users size={20} />
                      </div>
                      <span>
                        <strong>My Students</strong>
                        <small>View your learners</small>
                      </span>
                      <ArrowUpRight size={17} />
                    </button>
                  </div>
                </div>

                <div className="mentor-panel">
                  <div className="mentor-panel-heading">
                    <div>
                      <h2>Recent Activity</h2>
                      <p>Your latest mentoring updates</p>
                    </div>
                    <CalendarDays size={20} />
                  </div>

                  <div className="mentor-activity-empty">
                    <div className="mentor-activity-icon">
                      <Clock size={23} />
                    </div>

                    <h3>No recent activity</h3>

                    <p>Your course and student activities will appear here.</p>
                  </div>
                </div>
              </section>
            </>
          )}

          {activeSection === "courses" && (
            <section className="mentor-courses-section">
              <div className="mentor-section-heading">
                <div>
                  <h2>My Assigned Courses</h2>
                  <p>Courses assigned to you by the administrator.</p>
                </div>
                <span className="mentor-course-count">
                  {courses.length} Courses
                </span>
              </div>

              {coursesLoading ? (
                <div className="mentor-courses-message">
                  Loading your assigned courses...
                </div>
              ) : coursesError ? (
                <div className="mentor-courses-message error">
                  {coursesError}
                </div>
              ) : courses.length === 0 ? (
                <div className="mentor-courses-message">
                  <BookOpen size={35} />
                  <h3>No courses assigned yet</h3>
                  <p>
                    Your assigned courses will appear here once the
                    administrator assigns them to you.
                  </p>
                </div>
              ) : (
                <div className="mentor-courses-grid">
                  {courses.map((course) => (
                    <article className="mentor-course-card" key={course.id}>
                      <div className="mentor-course-card-top">
                        <div className="mentor-course-icon">
                          <BookOpen size={25} />
                        </div>

                        <span
                          className={`mentor-course-status ${
                            course.is_active ? "active" : "inactive"
                          }`}
                        >
                          {course.is_active ? "Active" : "Inactive"}
                        </span>
                      </div>

                      <h3>{course.title}</h3>

                      <p className="mentor-course-description">
                        {course.description ||
                          "No course description available."}
                      </p>

                      <div className="mentor-course-meta">
                        <span>{course.category || "General"}</span>
                        <span>{course.level || "All Levels"}</span>
                        {course.duration && <span>{course.duration}</span>}
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </section>
          )}

          {activeSection === "assignments" && (
            <section className="mentor-courses-section">
              <div className="mentor-page-heading mentor-assignment-heading">
                <div>
                  <p className="mentor-eyebrow">MENTOR WORKSPACE</p>
                  <h1>Assignments</h1>
                  <p>Manage assignments and review student submissions.</p>
                </div>
                <button
                  type="button"
                  className="mentor-create-assignment-button"
                  onClick={() => {
                    setCreateAssignmentError("");
                    setShowAssignmentForm(true);
                  }}
                >
                  <Plus size={18} /> Create Assignment
                </button>
              </div>

              {assignmentsLoading ? (
                <div className="mentor-courses-message">
                  Loading assignments...
                </div>
              ) : assignmentsError ? (
                <div className="mentor-courses-message error">
                  {assignmentsError}
                </div>
              ) : (
                <>
                  <div className="mentor-section-heading">
                    <div>
                      <h2>My Assignments</h2>
                      <p>Assignments created for your assigned courses.</p>
                    </div>
                    <span className="mentor-course-count">
                      {assignments.length} Assignments
                    </span>
                  </div>

                  <div className="mentor-stats-grid">
                    <div className="mentor-stat-card">
                      <h3>{assignments.length}</h3>
                      <p>Total Assignments</p>
                    </div>

                    <div className="mentor-stat-card">
                      <h3>{pendingEvaluations.length}</h3>
                      <p>Pending Reviews</p>
                    </div>
                  </div>
                  {deleteAssignmentError && (
                    <div className="mentor-form-error">
                      {deleteAssignmentError}
                    </div>
                  )}
                  {assignments.length === 0 ? (
                    <div className="mentor-courses-message">
                      <ClipboardList size={35} />
                      <h3>No assignments created yet</h3>
                      <p>
                        Your assignments will appear here once you create them.
                      </p>
                    </div>
                  ) : (
                    <div className="mentor-courses-grid">
                      {assignments.map((assignment) => (
                        <article
                          className="mentor-course-card"
                          key={assignment.id}
                        >
                          <div className="mentor-course-card-top">
                            <div className="mentor-course-icon">
                              <ClipboardList size={24} />
                            </div>

                            <span
                              className={`mentor-course-status ${
                                assignment.status === "published"
                                  ? "active"
                                  : "inactive"
                              }`}
                            >
                              {assignment.status}
                            </span>

                            {assignment.status === "draft" && (
                              <button
                                type="button"
                                className="mentor-publish-assignment-button"
                                onClick={() =>
                                  handlePublishAssignment(assignment)
                                }
                                disabled={
                                  publishingAssignmentId === assignment.id
                                }
                                title="Publish assignment"
                              >
                                {publishingAssignmentId === assignment.id
                                  ? "Publishing..."
                                  : "Publish"}
                              </button>
                            )}

                            <button
                              type="button"
                              className="mentor-delete-assignment-button"
                              onClick={() => handleDeleteAssignment(assignment)}
                              disabled={deletingAssignmentId === assignment.id}
                              title="Delete assignment"
                              aria-label={`Delete ${assignment.title}`}
                            >
                              <Trash2 size={17} />
                              {deletingAssignmentId === assignment.id
                                ? "Deleting..."
                                : ""}
                            </button>
                          </div>

                          <h3>{assignment.title}</h3>

                          <p className="mentor-course-description">
                            {assignment.description ||
                              "No assignment description available."}
                          </p>

                          <div className="mentor-course-meta">
                            <span>Total: {assignment.total_marks} marks</span>
                            <span>
                              Passing: {assignment.passing_marks} marks
                            </span>
                          </div>

                          <p className="mentor-course-description">
                            Due:{" "}
                            {assignment.due_date
                              ? new Date(
                                  assignment.due_date,
                                ).toLocaleDateString()
                              : "No due date"}
                          </p>
                        </article>
                      ))}
                    </div>
                  )}

                  <div
                    className="mentor-section-heading"
                    style={{ marginTop: "35px" }}
                  >
                    <div>
                      <h2>Pending Evaluations</h2>
                      <p>Student submissions waiting for your review.</p>
                    </div>
                  </div>

                  {pendingEvaluations.length === 0 ? (
                    <div className="mentor-courses-message">
                      <ClipboardList size={30} />
                      <h3>No pending evaluations</h3>
                      <p>There are no submissions waiting for review.</p>
                    </div>
                  ) : (
                    <div className="mentor-courses-grid">
                      {pendingEvaluations.map((submission) => (
                        <article
                          className="mentor-course-card mentor-submission-card"
                          key={submission.id}
                          role="button"
                          tabIndex={0}
                          onClick={() =>
                            navigate(
                              `/mentor/assignments/${submission.assignment_id}/submissions/${submission.id}`,
                            )
                          }
                          onKeyDown={(event) => {
                            if (event.key === "Enter" || event.key === " ") {
                              event.preventDefault();
                              navigate(
                                `/mentor/assignments/${submission.assignment_id}/submissions/${submission.id}`,
                              );
                            }
                          }}
                        >
                          <h3>{submission.student?.name || "Student"}</h3>
                          <p className="mentor-course-description">
                            {submission.student?.email || "No email available"}
                          </p>
                          <div className="mentor-course-meta">
                            <span>Submitted</span>
                            <span>
                              {submission.submitted_at
                                ? new Date(
                                    submission.submitted_at,
                                  ).toLocaleDateString()
                                : "Date unavailable"}
                            </span>
                          </div>
                        </article>
                      ))}
                    </div>
                  )}
                </>
              )}
            </section>
          )}

          {activeSection === "students" && (
            <div className="mentor-page-heading">
              <div>
                <p className="mentor-eyebrow">MENTOR WORKSPACE</p>
                <h1>Students</h1>
                <p>Manage your students here.</p>
              </div>
            </div>
          )}

          {showAssignmentForm && (
            <div
              className="mentor-modal-backdrop"
              onMouseDown={(event) => {
                if (event.target === event.currentTarget && !creatingAssignment)
                  setShowAssignmentForm(false);
              }}
            >
              <section
                className="mentor-assignment-modal"
                role="dialog"
                aria-modal="true"
                aria-labelledby="mentor-assignment-modal-title"
              >
                <div className="mentor-modal-heading">
                  <div>
                    <p className="mentor-eyebrow">NEW TASK</p>
                    <h2 id="mentor-assignment-modal-title">
                      Create Assignment
                    </h2>
                    <p>Choose a course and provide the assignment details.</p>
                  </div>
                  <button
                    type="button"
                    className="mentor-modal-close"
                    aria-label="Close"
                    disabled={creatingAssignment}
                    onClick={() => setShowAssignmentForm(false)}
                  >
                    <X size={20} />
                  </button>
                </div>

                <form
                  className="mentor-assignment-form"
                  onSubmit={(event) =>
                    handleCreateAssignment(event, "published")
                  }
                >
                  {createAssignmentError && (
                    <div className="mentor-form-error">
                      {createAssignmentError}
                    </div>
                  )}
                  <label>
                    Assignment title
                    <input
                      name="title"
                      value={assignmentForm.title}
                      onChange={handleAssignmentInput}
                      placeholder="e.g. Java OOP Practice"
                      required
                      maxLength={200}
                    />
                  </label>
                  <label>
                    Course
                    <select
                      name="course"
                      value={assignmentForm.course}
                      onChange={handleAssignmentInput}
                      required
                    >
                      <option value="">Select an assigned course</option>
                      {courses.map((course) => (
                        <option key={course.id} value={course.id}>
                          {course.title}
                        </option>
                      ))}
                    </select>
                    {courses.length === 0 && (
                      <small>
                        No assigned courses available. Assign a course before
                        creating an assignment.
                      </small>
                    )}
                  </label>
                  <label>
                    Description / Instructions
                    <textarea
                      name="description"
                      value={assignmentForm.description}
                      onChange={handleAssignmentInput}
                      rows={4}
                      placeholder="Explain what students need to complete..."
                    />
                  </label>
                  <div className="mentor-form-two-columns">
                    <label>
                      Total marks
                      <input
                        type="number"
                        name="total_marks"
                        min="1"
                        value={assignmentForm.total_marks}
                        onChange={handleAssignmentInput}
                        required
                      />
                    </label>
                    <label>
                      Passing marks
                      <input
                        type="number"
                        name="passing_marks"
                        min="0"
                        value={assignmentForm.passing_marks}
                        onChange={handleAssignmentInput}
                        required
                      />
                    </label>
                  </div>
                  <label>
                    Due date (optional)
                    <input
                      type="datetime-local"
                      name="due_date"
                      value={assignmentForm.due_date}
                      onChange={handleAssignmentInput}
                    />
                  </label>
                  <label className="mentor-checkbox-label">
                    <input
                      type="checkbox"
                      name="allow_resubmission"
                      checked={assignmentForm.allow_resubmission}
                      onChange={handleAssignmentInput}
                    />
                    Allow students to resubmit after feedback
                  </label>
                  <div className="mentor-assignment-form-actions">
                    <button
                      type="button"
                      className="mentor-cancel-button"
                      disabled={creatingAssignment}
                      onClick={() => setShowAssignmentForm(false)}
                    >
                      Cancel
                    </button>
                    <button
                      type="button"
                      className="mentor-draft-button"
                      disabled={
                        creatingAssignment ||
                        !assignmentForm.title.trim() ||
                        !assignmentForm.course
                      }
                      onClick={(event) =>
                        handleCreateAssignment(event, "draft")
                      }
                    >
                      {creatingAssignment ? "Saving..." : "Save Draft"}
                    </button>
                    <button
                      type="submit"
                      className="mentor-create-assignment-button"
                      disabled={creatingAssignment || courses.length === 0}
                    >
                      {creatingAssignment
                        ? "Publishing..."
                        : "Publish Assignment"}
                    </button>
                  </div>
                </form>
              </section>
            </div>
          )}

          <footer className="mentor-footer">
            <p>
              © {new Date().getFullYear()} RaushByte Learn. All rights reserved.
            </p>
            <span>Mentor Dashboard</span>
          </footer>
        </div>
      </main>
    </div>
  );
}

export default MentorDashboard;
