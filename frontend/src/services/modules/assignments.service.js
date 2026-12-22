import { API_BASE_URL, getAuthHeaders } from "../api";

export const getStudentAssignments = async () => {
  const response = await fetch(`${API_BASE_URL}/students/assignments/`, {
    method: "GET",
    headers: getAuthHeaders(),
  });

  const data = await response.json();

  if (!response.ok) {
    throw data;
  }

  return data;
};
