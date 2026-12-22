import { API_BASE_URL, getAuthHeaders } from "../api";

// Fetch submissions belonging to the logged-in student.
export const getMySubmissions = async () => {
  const response = await fetch(`${API_BASE_URL}/submissions/`, {
    method: "GET",
    headers: getAuthHeaders(),
  });

  const data = await response.json();

  if (!response.ok) {
    throw data;
  }

  return data;
};

// Submit an assignment or submit it again when resubmission is allowed.
export const submitAssignment = async ({ assignmentId, textAnswer, file }) => {
  const formData = new FormData();

  formData.append("assignment", assignmentId);

  if (textAnswer?.trim()) {
    formData.append("text_answer", textAnswer.trim());
  }

  if (file) {
    formData.append("file", file);
  }

  const response = await fetch(`${API_BASE_URL}/submissions/`, {
    method: "POST",
    headers: getAuthHeaders(true),
    body: formData,
  });

  const data = await response.json();

  if (!response.ok) {
    throw data;
  }

  return data;
};
