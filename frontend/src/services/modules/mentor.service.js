import { API_BASE_URL, getAuthHeaders } from "../api";

// Fetch courses assigned to the logged-in mentor.
export const getMentorCourses = async () => {
  const response = await fetch(`${API_BASE_URL}/mentors/courses/`, {
    method: "GET",
    headers: getAuthHeaders(),
  });

  const data = await response.json();

  if (!response.ok) {
    throw data;
  }

  return data;
};

// Fetch details of a specific assigned course.
export const getMentorCourseDetails = async (courseId) => {
  const response = await fetch(`${API_BASE_URL}/mentors/courses/${courseId}/`, {
    method: "GET",
    headers: getAuthHeaders(),
  });

  const data = await response.json();

  if (!response.ok) {
    throw data;
  }

  return data;
};

// Fetch students enrolled in an assigned course.
export const getMentorCourseStudents = async (courseId) => {
  const response = await fetch(
    `${API_BASE_URL}/mentors/courses/${courseId}/students/`,
    {
      method: "GET",
      headers: getAuthHeaders(),
    },
  );

  const data = await response.json();

  if (!response.ok) {
    throw data;
  }

  return data;
};

// Fetch statistics for an assigned course.
export const getMentorCourseStatistics = async (courseId) => {
  const response = await fetch(
    `${API_BASE_URL}/mentors/courses/${courseId}/statistics/`,
    {
      method: "GET",
      headers: getAuthHeaders(),
    },
  );

  const data = await response.json();

  if (!response.ok) {
    throw data;
  }

  return data;
};

// Fetch assignments created by the logged-in mentor.
export const getMentorAssignments = async () => {
  const response = await fetch(`${API_BASE_URL}/mentors/assignments/`, {
    method: "GET",
    headers: getAuthHeaders(),
  });

  const data = await response.json();

  if (!response.ok) {
    throw data;
  }

  return data;
};

// Fetch submissions awaiting evaluation.
export const getMentorPendingEvaluations = async () => {
  const response = await fetch(
    `${API_BASE_URL}/mentors/assignments/pending-evaluation/`,
    {
      method: "GET",
      headers: getAuthHeaders(),
    },
  );

  const data = await response.json();

  if (!response.ok) {
    throw data;
  }

  return data;
};

export const createMentorAssignment = async (assignmentData) => {
  const response = await fetch(`${API_BASE_URL}/mentors/assignments/`, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify(assignmentData),
  });

  const data = await response.json();

  if (!response.ok) {
    throw data;
  }

  return data;
};

// Delete or archive an assignment.
export const deleteMentorAssignment = async (assignmentId) => {
  const response = await fetch(
    `${API_BASE_URL}/mentors/assignments/${assignmentId}/`,
    {
      method: "DELETE",
      headers: getAuthHeaders(),
    },
  );

  // Backend returns 204 when deleted or 200 when archived.
  if (response.status === 204) {
    return { success: true, archived: false };
  }

  const data = await response.json();

  if (!response.ok) {
    throw data;
  }

  return {
    success: true,
    archived: true,
    message: data.detail,
  };
};

// Publish an existing draft assignment.
export const publishMentorAssignment = async (assignmentId) => {
  const response = await fetch(
    `${API_BASE_URL}/mentors/assignments/${assignmentId}/publish/`,
    {
      method: "POST",
      headers: getAuthHeaders(),
    },
  );

  const data = await response.json();

  if (!response.ok) {
    throw data;
  }

  return data;
};

// Fetch details of a specific student submission.
export const getMentorSubmission = async (assignmentId, submissionId) => {
  const response = await fetch(
    `${API_BASE_URL}/mentors/assignments/${assignmentId}/submissions/${submissionId}/`,
    {
      method: "GET",
      headers: getAuthHeaders(),
    },
  );

  const data = await response.json();

  if (!response.ok) {
    throw data;
  }

  return data;
};

// Submit marks and feedback for a student submission.
export const gradeMentorSubmission = async (
  assignmentId,
  submissionId,
  gradeData,
) => {
  const response = await fetch(
    `${API_BASE_URL}/mentors/assignments/${assignmentId}/submissions/${submissionId}/grade/`,
    {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify(gradeData),
    },
  );

  const data = await response.json();

  if (!response.ok) {
    throw data;
  }

  return data;
};
