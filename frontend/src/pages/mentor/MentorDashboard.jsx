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
  Pencil,
  X,
} from "lucide-react";

import { useAuth } from "../../context/AuthContext";
import CertificateApprovals from "./CertificateApprovals";

import "./MentorDashboard.css";
import {
  getMentorCourses,
  getMentorAssignments,
  getMentorPendingEvaluations,
  getMentorAssignmentSubmissions,
  requestMentorResubmission,
  createMentorAssignment,
  updateMentorAssignment,
  getMentorCourseStudents,
  getMentorCourseStudentDetails,
} from "../../services/modules/mentor.service";

function MentorDashboard() {
  const [activeSection, setActiveSection] = useState("overview");
  const [courses, setCourses] = useState([]);
  const [coursesLoading, setCoursesLoading] = useState(false);
  const [coursesError, setCoursesError] = useState("");
  const [mentorStudents, setMentorStudents] = useState([]);
  const [studentsLoading, setStudentsLoading] = useState(false);
  const [studentsError, setStudentsError] = useState("");
  const [studentSearch, setStudentSearch] = useState("");
  const [studentCourseFilter, setStudentCourseFilter] = useState("all");
  const [selectedStudent, setSelectedStudent] = useState(null);
  const [studentDetails, setStudentDetails] = useState(null);
  const [detailsLoading, setDetailsLoading] = useState(false);
  const [detailsError, setDetailsError] = useState("");
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [assignments, setAssignments] = useState([]);
  const [pendingEvaluations, setPendingEvaluations] = useState([]);
  const [gradedSubmissions, setGradedSubmissions] = useState([]);
  const [resubmissionLoadingId, setResubmissionLoadingId] = useState(null);
  const [assignmentsLoading, setAssignmentsLoading] = useState(false);
  const [assignmentsError, setAssignmentsError] = useState("");
  const [showAssignmentForm, setShowAssignmentForm] = useState(false);
  const [creatingAssignment, setCreatingAssignment] = useState(false);
  const [editingAssignmentId, setEditingAssignmentId] = useState(null);
  const [createAssignmentError, setCreateAssignmentError] = useState("");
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
    { id: "certificates", label: "Certificate Approvals", icon: GraduationCap },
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
    certificates: "Certificate Approvals",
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
    if (activeSection !== "students") return;

    let cancelled = false;

    const fetchStudents = async () => {
      try {
        setStudentsLoading(true);
        setStudentsError("");
        setMentorStudents([]);

        // First fetch only courses assigned to the logged-in mentor.
        const courseData = await getMentorCourses();
        const assignedCourses = Array.isArray(courseData)
          ? courseData
          : courseData.results || [];

        if (cancelled) return;
        setCourses(assignedCourses);

        // The backend verifies the mentor's assignment for every course.
        const courseStudentResponses = await Promise.all(
          assignedCourses.map(async (course) => {
            const response = await getMentorCourseStudents(course.id);
            const students = Array.isArray(response)
              ? response
              : response.results || [];

            return students.map((student) => ({
              ...student,
              course_id: String(course.id),
              course_title: course.title || course.name || "Untitled course",
            }));
          }),
        );

        if (!cancelled) {
          setMentorStudents(courseStudentResponses.flat());
        }
      } catch (error) {
        console.error("Failed to fetch mentor students:", error);
        if (!cancelled) {
          setStudentsError(
            error?.detail ||
              error?.message ||
              "Unable to load students from your assigned courses.",
          );
        }
      } finally {
        if (!cancelled) setStudentsLoading(false);
      }
    };

    fetchStudents();
    return () => {
      cancelled = true;
    };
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

        const assignmentList = Array.isArray(assignmentData)
          ? assignmentData
          : assignmentData.results || [];

        setAssignments(assignmentList);
        setPendingEvaluations(
          Array.isArray(pendingData) ? pendingData : pendingData.results || [],
        );
        setCourses(
          Array.isArray(courseData) ? courseData : courseData.results || [],
        );

        // Pending evaluations contains only ungraded submissions.
        // Fetch each assignment's submissions to include previously graded work.
        const submissionResponses = await Promise.all(
          assignmentList.map((assignment) =>
            getMentorAssignmentSubmissions(assignment.id),
          ),
        );

        const allSubmissions = submissionResponses.flatMap((response) =>
          Array.isArray(response) ? response : response.results || [],
        );

        setGradedSubmissions(
          allSubmissions.filter(
            (submission) =>
              submission.is_graded === true ||
              submission.status === "graded" ||
              submission.status === "reviewed",
          ),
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

  const handleViewStudentDetails = async (student) => {
    setSelectedStudent(student);
    setStudentDetails(null);
    setDetailsError("");
    setDetailsLoading(true);

    try {
      const data = await getMentorCourseStudentDetails(
        student.course_id,
        student.id,
      );
      setStudentDetails(data);
    } catch (error) {
      console.error("Failed to fetch student details:", error);
      const detail = error?.detail || error?.message || error;
      setDetailsError(
        typeof detail === "string" ? detail : JSON.stringify(detail),
      );
    } finally {
      setDetailsLoading(false);
    }
  };

  const closeStudentDetails = () => {
    setSelectedStudent(null);
    setStudentDetails(null);
    setDetailsError("");
  };

  const handleAssignmentInput = (event) => {
    const { name, value, type, checked } = event.target;
    setAssignmentForm((current) => ({
      ...current,
      [name]: type === "checkbox" ? checked : value,
    }));
  };

  const openSubmission = (submission) => {
    navigate(
      `/mentor/assignments/${submission.assignment_id}/submissions/${submission.id}`,
    );
  };

  const handleRequestResubmission = async (submission) => {
    const studentName = submission.student?.name || "this student";
    const confirmed = window.confirm(
      `Request a new submission from ${studentName}? The current marks will be cleared and the student will be able to submit corrections.`,
    );

    if (!confirmed) return;

    try {
      setResubmissionLoadingId(submission.id);
      await requestMentorResubmission(submission.assignment_id, submission.id);

      // The backend clears the grade and changes the status to
      // resubmission_requested, so this item is no longer graded.
      setGradedSubmissions((current) =>
        current.filter((item) => item.id !== submission.id),
      );

      const pendingData = await getMentorPendingEvaluations();
      setPendingEvaluations(
        Array.isArray(pendingData) ? pendingData : pendingData.results || [],
      );

      window.alert(
        "Resubmission requested. The student can now submit corrections.",
      );
    } catch (error) {
      const detail =
        error?.detail || error?.message || "Unable to request resubmission.";
      window.alert(
        typeof detail === "string" ? detail : JSON.stringify(detail),
      );
    } finally {
      setResubmissionLoadingId(null);
    }
  };

  const resetAssignmentForm = () => {
    setAssignmentForm({
      title: "",
      description: "",
      course: "",
      total_marks: 100,
      passing_marks: 50,
      due_date: "",
      allow_resubmission: true,
    });
    setEditingAssignmentId(null);
  };

  const openEditAssignment = (assignment) => {
    const dueDate = assignment.due_date ? new Date(assignment.due_date) : null;
    const localDueDate =
      dueDate && !Number.isNaN(dueDate.getTime())
        ? new Date(dueDate.getTime() - dueDate.getTimezoneOffset() * 60000)
            .toISOString()
            .slice(0, 16)
        : "";

    setAssignmentForm({
      title: assignment.title || "",
      description: assignment.description || "",
      course: String(
        typeof assignment.course === "object"
          ? assignment.course?.id || ""
          : assignment.course || "",
      ),
      total_marks: assignment.total_marks ?? 100,
      passing_marks: assignment.passing_marks ?? 50,
      due_date: localDueDate,
      allow_resubmission: Boolean(assignment.allow_resubmission),
    });
    setEditingAssignmentId(assignment.id);
    setCreateAssignmentError("");
    setShowAssignmentForm(true);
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
      const payload = {
        ...assignmentForm,
        course: assignmentForm.course,
        total_marks: Number(assignmentForm.total_marks),
        passing_marks: Number(assignmentForm.passing_marks),
        due_date: assignmentForm.due_date
          ? new Date(assignmentForm.due_date).toISOString()
          : null,
      };

      if (editingAssignmentId) {
        await updateMentorAssignment(editingAssignmentId, payload);
      } else {
        await createMentorAssignment({ ...payload, status });
      }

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
      resetAssignmentForm();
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
                    resetAssignmentForm();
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
                            <button
                              type="button"
                              className="mentor-draft-button"
                              onClick={() => openEditAssignment(assignment)}
                              aria-label={`Edit ${assignment.title}`}
                            >
                              <Pencil size={15} /> Edit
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
                          className="mentor-course-card"
                          key={submission.id}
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
                          <button
                            type="button"
                            className="mentor-create-assignment-button"
                            onClick={() => openSubmission(submission)}
                          >
                            Review Submission
                            <ArrowUpRight size={16} />
                          </button>
                        </article>
                      ))}
                    </div>
                  )}

                  <div
                    className="mentor-section-heading"
                    style={{ marginTop: "35px" }}
                  >
                    <div>
                      <h2>Graded Submissions</h2>
                      <p>Review previous evaluations or request corrections.</p>
                    </div>
                    <span className="mentor-course-count">
                      {gradedSubmissions.length} Graded
                    </span>
                  </div>

                  {gradedSubmissions.length === 0 ? (
                    <div className="mentor-courses-message">
                      <GraduationCap size={30} />
                      <h3>No graded submissions</h3>
                      <p>Evaluated student submissions will appear here.</p>
                    </div>
                  ) : (
                    <div className="mentor-courses-grid">
                      {gradedSubmissions.map((submission) => {
                        const assignment = assignments.find(
                          (item) =>
                            String(item.id) ===
                            String(submission.assignment_id),
                        );
                        const canRequestResubmission =
                          Boolean(assignment?.allow_resubmission) &&
                          assignment?.status !== "closed";

                        return (
                          <article
                            className="mentor-course-card"
                            key={submission.id}
                          >
                            <div className="mentor-course-card-top">
                              <div className="mentor-course-icon">
                                <GraduationCap size={24} />
                              </div>
                              <span className="mentor-course-status active">
                                {submission.status || "graded"}
                              </span>
                            </div>

                            <h3>{submission.student?.name || "Student"}</h3>
                            <p className="mentor-course-description">
                              {submission.student?.email ||
                                "No email available"}
                            </p>
                            <p className="mentor-course-description">
                              {submission.assignment_title ||
                                assignment?.title ||
                                "Assignment"}
                            </p>

                            <div className="mentor-course-meta">
                              <span>
                                Marks: {submission.marks_obtained ?? "—"}
                                {assignment?.total_marks
                                  ? ` / ${assignment.total_marks}`
                                  : ""}
                              </span>
                              <span>
                                {submission.reviewed_at
                                  ? new Date(
                                      submission.reviewed_at,
                                    ).toLocaleDateString()
                                  : submission.submitted_at
                                    ? new Date(
                                        submission.submitted_at,
                                      ).toLocaleDateString()
                                    : "Date unavailable"}
                              </span>
                            </div>

                            {submission.feedback && (
                              <p className="mentor-course-description">
                                Feedback: {submission.feedback}
                              </p>
                            )}

                            <div className="mentor-assignment-form-actions">
                              <button
                                type="button"
                                className="mentor-draft-button"
                                onClick={() => openSubmission(submission)}
                              >
                                View Details
                              </button>

                              {canRequestResubmission && (
                                <button
                                  type="button"
                                  className="mentor-create-assignment-button"
                                  disabled={
                                    resubmissionLoadingId === submission.id
                                  }
                                  onClick={() =>
                                    handleRequestResubmission(submission)
                                  }
                                >
                                  {resubmissionLoadingId === submission.id
                                    ? "Requesting..."
                                    : "Request Resubmission"}
                                </button>
                              )}
                            </div>

                            {assignment && !assignment.allow_resubmission && (
                              <small>
                                Resubmission is disabled for this assignment.
                              </small>
                            )}
                          </article>
                        );
                      })}
                    </div>
                  )}
                </>
              )}
            </section>
          )}

          {activeSection === "students" && (
            <section className="mentor-students-page">
              <div className="mentor-page-heading">
                <div>
                  <p className="mentor-eyebrow">MENTOR WORKSPACE</p>
                  <h1>Students</h1>
                  <p>Students enrolled in your assigned courses.</p>
                </div>
                <div className="mentor-students-count">
                  <strong>{mentorStudents.length}</strong>
                  <span>Course enrollments</span>
                </div>
              </div>

              <div className="mentor-students-toolbar">
                <div className="mentor-students-search">
                  <Search size={17} />
                  <input
                    type="search"
                    value={studentSearch}
                    onChange={(event) => setStudentSearch(event.target.value)}
                    placeholder="Search by student name or email..."
                    aria-label="Search students"
                  />
                </div>
                <select
                  value={studentCourseFilter}
                  onChange={(event) =>
                    setStudentCourseFilter(event.target.value)
                  }
                  aria-label="Filter students by course"
                >
                  <option value="all">All assigned courses</option>
                  {courses.map((course) => (
                    <option key={course.id} value={String(course.id)}>
                      {course.title || course.name || "Untitled course"}
                    </option>
                  ))}
                </select>
              </div>

              {studentsLoading ? (
                <div className="mentor-students-state">
                  Loading your students...
                </div>
              ) : studentsError ? (
                <div className="mentor-students-state error">
                  {studentsError}
                </div>
              ) : (
                (() => {
                  const query = studentSearch.trim().toLowerCase();
                  const filteredStudents = mentorStudents.filter((student) => {
                    const name =
                      `${student.first_name || ""} ${student.last_name || ""}`.trim();
                    const matchesSearch =
                      !query ||
                      name.toLowerCase().includes(query) ||
                      (student.username || "").toLowerCase().includes(query) ||
                      (student.email || "").toLowerCase().includes(query);
                    const matchesCourse =
                      studentCourseFilter === "all" ||
                      student.course_id === studentCourseFilter;
                    return matchesSearch && matchesCourse;
                  });

                  return filteredStudents.length > 0 ? (
                    <div className="mentor-students-table-wrap">
                      <table className="mentor-students-table">
                        <thead>
                          <tr>
                            <th>Student</th>
                            <th>Email</th>
                            <th>Course</th>
                            <th>Enrolled</th>
                            <th>Action</th>
                          </tr>
                        </thead>
                        <tbody>
                          {filteredStudents.map((student) => {
                            const fullName =
                              `${student.first_name || ""} ${student.last_name || ""}`.trim();
                            return (
                              <tr key={`${student.course_id}-${student.id}`}>
                                <td>
                                  <div className="mentor-student-identity">
                                    <span className="mentor-student-avatar">
                                      {(fullName || student.username || "S")
                                        .charAt(0)
                                        .toUpperCase()}
                                    </span>
                                    <div>
                                      <strong>
                                        {fullName ||
                                          student.username ||
                                          "Student"}
                                      </strong>
                                      <small>
                                        @{student.username || "student"}
                                      </small>
                                    </div>
                                  </div>
                                </td>
                                <td>{student.email || "—"}</td>
                                <td>{student.course_title}</td>
                                <td>
                                  {student.enrolled_at
                                    ? new Date(
                                        student.enrolled_at,
                                      ).toLocaleDateString()
                                    : "—"}
                                </td>
                                <td>
                                  <button
                                    type="button"
                                    className="mentor-view-details-button"
                                    onClick={() =>
                                      handleViewStudentDetails(student)
                                    }
                                  >
                                    View Details
                                  </button>
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  ) : (
                    <div className="mentor-students-state">
                      {mentorStudents.length === 0
                        ? "No students are currently enrolled in your assigned courses."
                        : "No students match your search or selected course."}
                    </div>
                  );
                })()
              )}
            </section>
          )}

          {selectedStudent && (
            <div
              className="mentor-modal-backdrop"
              onMouseDown={(event) => {
                if (event.target === event.currentTarget && !detailsLoading) {
                  closeStudentDetails();
                }
              }}
            >
              <section
                className="mentor-student-details-modal"
                role="dialog"
                aria-modal="true"
                aria-labelledby="mentor-student-details-title"
              >
                <div className="mentor-modal-heading">
                  <div>
                    <p className="mentor-eyebrow">STUDENT OVERVIEW</p>
                    <h2 id="mentor-student-details-title">
                      {studentDetails?.student?.full_name ||
                        `${selectedStudent.first_name || ""} ${selectedStudent.last_name || ""}`.trim() ||
                        selectedStudent.username ||
                        "Student Details"}
                    </h2>
                    <p>
                      {studentDetails?.course?.title ||
                        selectedStudent.course_title}
                    </p>
                  </div>
                  <button
                    type="button"
                    className="mentor-modal-close"
                    aria-label="Close student details"
                    onClick={closeStudentDetails}
                  >
                    <X size={20} />
                  </button>
                </div>

                {detailsLoading ? (
                  <div className="mentor-students-state">
                    Loading student details...
                  </div>
                ) : detailsError ? (
                  <div className="mentor-students-state error">
                    {detailsError}
                  </div>
                ) : studentDetails ? (
                  <div className="mentor-student-details-content">
                    <section className="mentor-details-section">
                      <h3>Student Profile</h3>
                      <div className="mentor-details-profile">
                        <span className="mentor-student-avatar">
                          {(
                            studentDetails.student?.full_name ||
                            studentDetails.student?.username ||
                            "S"
                          )
                            .charAt(0)
                            .toUpperCase()}
                        </span>
                        <div>
                          <strong>
                            {studentDetails.student?.full_name ||
                              studentDetails.student?.username ||
                              "Student"}
                          </strong>
                          <span>
                            @{studentDetails.student?.username || "—"}
                          </span>
                          <span>
                            {studentDetails.student?.email ||
                              "No email available"}
                          </span>
                        </div>
                      </div>
                    </section>

                    <section className="mentor-details-section">
                      <h3>Course Progress</h3>
                      <div className="mentor-details-progress">
                        <div className="mentor-details-progress-heading">
                          <strong>Overall progress</strong>
                          <strong>
                            {studentDetails.progress?.percentage ?? 0}%
                          </strong>
                        </div>
                        <div className="mentor-details-progress-track">
                          <div
                            className="mentor-details-progress-fill"
                            style={{
                              width: `${Math.min(100, Math.max(0, Number(studentDetails.progress?.percentage) || 0))}%`,
                            }}
                          />
                        </div>
                        <p>
                          {studentDetails.progress?.completed_lessons ?? 0} of{" "}
                          {studentDetails.progress?.total_lessons ?? 0} lessons
                          completed
                        </p>
                      </div>
                      <h4>Lessons</h4>
                      {studentDetails.progress?.lessons?.length ? (
                        <div className="mentor-details-list">
                          {studentDetails.progress.lessons.map((lesson) => (
                            <div
                              className="mentor-details-list-item"
                              key={lesson.id}
                            >
                              <div>
                                <strong>
                                  {lesson.title || "Untitled lesson"}
                                </strong>
                                <small>
                                  {lesson.module_title || "Course lesson"}
                                </small>
                              </div>
                              <span
                                className={
                                  lesson.completed ? "completed" : "pending"
                                }
                              >
                                {lesson.completed
                                  ? "Completed"
                                  : "Not completed"}
                              </span>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="mentor-details-empty">
                          No lesson details available.
                        </p>
                      )}
                    </section>

                    <section className="mentor-details-section">
                      <h3>Quiz Performance</h3>
                      {studentDetails.quizzes?.length ? (
                        <div className="mentor-details-list">
                          {studentDetails.quizzes.map((quiz, index) => {
                            const result = quiz.result || {};
                            const quizStatus =
                              result.status || quiz.status || "not available";
                            return (
                              <article
                                className="mentor-details-card"
                                key={quiz.id || quiz.quiz_id || index}
                              >
                                <div className="mentor-details-card-heading">
                                  <strong>
                                    {quiz.title ||
                                      quiz.quiz_title ||
                                      `Quiz ${index + 1}`}
                                  </strong>
                                  <span
                                    className={
                                      quizStatus === "passed"
                                        ? "completed"
                                        : quizStatus === "failed"
                                          ? "failed"
                                          : "pending"
                                    }
                                  >
                                    {quizStatus.replaceAll("_", " ")}
                                  </span>
                                </div>
                                <p>
                                  Score:{" "}
                                  {result.obtained_marks ?? quiz.score ?? "—"} /{" "}
                                  {result.total_marks ?? "—"}
                                  {result.percentage != null
                                    ? ` (${result.percentage}%)`
                                    : ""}
                                </p>
                                <small>
                                  {quiz.submitted_at
                                    ? `Submitted: ${new Date(quiz.submitted_at).toLocaleString()}`
                                    : "Not submitted"}
                                </small>
                              </article>
                            );
                          })}
                        </div>
                      ) : (
                        <p className="mentor-details-empty">
                          No quiz attempts found.
                        </p>
                      )}
                    </section>

                    <section className="mentor-details-section">
                      <h3>Assignments</h3>
                      {studentDetails.assignments?.length ? (
                        <div className="mentor-details-list">
                          {studentDetails.assignments.map((assignment) => {
                            const submission = assignment.submission;
                            const status = !submission
                              ? "pending"
                              : submission.is_graded ||
                                  submission.status === "graded"
                                ? "graded"
                                : submission.status || "submitted";
                            return (
                              <article
                                className="mentor-details-card"
                                key={assignment.id}
                              >
                                <div className="mentor-details-card-heading">
                                  <strong>
                                    {assignment.title || "Assignment"}
                                  </strong>
                                  <span
                                    className={
                                      status === "graded"
                                        ? "completed"
                                        : status === "pending"
                                          ? "pending"
                                          : ""
                                    }
                                  >
                                    {status.replaceAll("_", " ")}
                                  </span>
                                </div>
                                <p>
                                  Marks: {submission?.marks_obtained ?? "—"} /{" "}
                                  {assignment.total_marks ?? "—"}
                                </p>
                                {submission?.submitted_at && (
                                  <small>
                                    Submitted:{" "}
                                    {new Date(
                                      submission.submitted_at,
                                    ).toLocaleString()}
                                  </small>
                                )}
                                {submission?.feedback && (
                                  <p>Feedback: {submission.feedback}</p>
                                )}
                              </article>
                            );
                          })}
                        </div>
                      ) : (
                        <p className="mentor-details-empty">
                          No assignments found for this course.
                        </p>
                      )}
                    </section>
                  </div>
                ) : null}
              </section>
            </div>
          )}

          {activeSection === "certificates" && <CertificateApprovals />}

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
                    <p className="mentor-eyebrow">
                      {editingAssignmentId ? "EDIT TASK" : "NEW TASK"}
                    </p>
                    <h2 id="mentor-assignment-modal-title">
                      {editingAssignmentId
                        ? "Edit Assignment"
                        : "Create Assignment"}
                    </h2>
                    <p>
                      {editingAssignmentId
                        ? "Update the assignment details and resubmission settings."
                        : "Choose a course and provide the assignment details."}
                    </p>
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
                    {!editingAssignmentId && (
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
                    )}
                    <button
                      type="submit"
                      className="mentor-create-assignment-button"
                      disabled={creatingAssignment || courses.length === 0}
                    >
                      {creatingAssignment
                        ? editingAssignmentId
                          ? "Saving..."
                          : "Publishing..."
                        : editingAssignmentId
                          ? "Save Changes"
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
