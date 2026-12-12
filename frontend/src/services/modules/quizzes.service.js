import { API_BASE_URL, getAuthHeaders } from "../api";

// ==================== QUIZ APIs ====================

// Get all quizzes (optionally filter by module)
export async function getQuizzes(moduleId = null) {
  const params = new URLSearchParams();

  if (moduleId) {
    params.append("module_id", moduleId);
  }

  const query = params.toString();
  const url = `${API_BASE_URL}/quizzes/${query ? `?${query}` : ""}`;

  const response = await fetch(url, {
    method: "GET",
    headers: getAuthHeaders(),
  });

  const data = await response.json();
  if (!response.ok) throw data;

  return data;
}

// Get a single quiz
export async function getQuizById(quizId) {
  const response = await fetch(`${API_BASE_URL}/quizzes/${quizId}/`, {
    method: "GET",
    headers: getAuthHeaders(),
  });

  const data = await response.json();
  if (!response.ok) throw data;

  return data;
}

// Create a quiz
export async function createQuiz(quizData) {
  const response = await fetch(`${API_BASE_URL}/quizzes/`, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify(quizData),
  });

  const data = await response.json();
  if (!response.ok) throw data;

  return data;
}

// Update a quiz
export async function updateQuiz(quizId, quizData) {
  const response = await fetch(`${API_BASE_URL}/quizzes/${quizId}/`, {
    method: "PATCH",
    headers: getAuthHeaders(),
    body: JSON.stringify(quizData),
  });

  const data = await response.json();
  if (!response.ok) throw data;

  return data;
}

// Delete a quiz
export async function deleteQuiz(quizId) {
  const response = await fetch(`${API_BASE_URL}/quizzes/${quizId}/`, {
    method: "DELETE",
    headers: getAuthHeaders(),
  });

  if (!response.ok) {
    const data = await response.json();
    throw data;
  }

  return true;
}

// ==================== QUESTION APIs ====================

// Get questions for a quiz
export async function getQuestions(quizId) {
  const response = await fetch(`${API_BASE_URL}/questions/?quiz_id=${quizId}`, {
    method: "GET",
    headers: getAuthHeaders(),
  });

  const data = await response.json();
  if (!response.ok) throw data;

  return data;
}

// Create a question
export async function createQuestion(questionData) {
  const response = await fetch(`${API_BASE_URL}/questions/`, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify(questionData),
  });

  const data = await response.json();
  if (!response.ok) throw data;

  return data;
}

// Update a question
export async function updateQuestion(questionId, questionData) {
  const response = await fetch(`${API_BASE_URL}/questions/${questionId}/`, {
    method: "PATCH",
    headers: getAuthHeaders(),
    body: JSON.stringify(questionData),
  });

  const data = await response.json();
  if (!response.ok) throw data;

  return data;
}

// Delete a question
export async function deleteQuestion(questionId) {
  const response = await fetch(`${API_BASE_URL}/questions/${questionId}/`, {
    method: "DELETE",
    headers: getAuthHeaders(),
  });

  if (!response.ok) {
    const data = await response.json();
    throw data;
  }

  return true;
}

// ==================== OPTION APIs ====================

// Get options for a question
export async function getOptions(questionId) {
  const response = await fetch(
    `${API_BASE_URL}/options/?question_id=${questionId}`,
    {
      method: "GET",
      headers: getAuthHeaders(),
    },
  );

  const data = await response.json();
  if (!response.ok) throw data;

  return data;
}

// Create an option
export async function createOption(optionData) {
  const response = await fetch(`${API_BASE_URL}/options/`, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify(optionData),
  });

  const data = await response.json();
  if (!response.ok) throw data;

  return data;
}

// Update an option
export async function updateOption(optionId, optionData) {
  const response = await fetch(`${API_BASE_URL}/options/${optionId}/`, {
    method: "PATCH",
    headers: getAuthHeaders(),
    body: JSON.stringify(optionData),
  });

  const data = await response.json();
  if (!response.ok) throw data;

  return data;
}

// Delete an option
export async function deleteOption(optionId) {
  const response = await fetch(`${API_BASE_URL}/options/${optionId}/`, {
    method: "DELETE",
    headers: getAuthHeaders(),
  });

  if (!response.ok) {
    const data = await response.json();
    throw data;
  }

  return true;
}

// ==================== QUIZ ATTEMPT APIs ====================

// Start a quiz attempt
export async function startQuizAttempt(quizId) {
  const response = await fetch(`${API_BASE_URL}/quiz-attempts/`, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify({
      quiz: quizId,
    }),
  });

  const data = await response.json();
  if (!response.ok) throw data;

  return data;
}

// Get quiz attempts
export async function getQuizAttempts(quizId = null) {
  const params = new URLSearchParams();

  if (quizId) {
    params.append("quiz_id", quizId);
  }

  const query = params.toString();
  const url = `${API_BASE_URL}/quiz-attempts/${query ? `?${query}` : ""}`;

  const response = await fetch(url, {
    method: "GET",
    headers: getAuthHeaders(),
  });

  const data = await response.json();
  if (!response.ok) throw data;

  return data;
}

// Get a specific quiz attempt
export async function getQuizAttemptById(attemptId) {
  const response = await fetch(`${API_BASE_URL}/quiz-attempts/${attemptId}/`, {
    method: "GET",
    headers: getAuthHeaders(),
  });

  const data = await response.json();
  if (!response.ok) throw data;

  return data;
}

// ==================== STUDENT ANSWER APIs ====================

// Save a student's answer
export async function saveStudentAnswer(answerData) {
  const response = await fetch(`${API_BASE_URL}/student-answers/`, {
    method: "POST",
    headers: getAuthHeaders(),
    body: JSON.stringify(answerData),
  });

  const data = await response.json();
  if (!response.ok) throw data;

  return data;
}

// Update an existing student answer
export async function updateStudentAnswer(answerId, answerData) {
  const response = await fetch(`${API_BASE_URL}/student-answers/${answerId}/`, {
    method: "PATCH",
    headers: getAuthHeaders(),
    body: JSON.stringify(answerData),
  });

  const data = await response.json();
  if (!response.ok) throw data;

  return data;
}

// Get answers for an attempt
export async function getStudentAnswers(attemptId) {
  const response = await fetch(
    `${API_BASE_URL}/student-answers/?quiz_attempt_id=${attemptId}`,
    {
      method: "GET",
      headers: getAuthHeaders(),
    },
  );

  const data = await response.json();
  if (!response.ok) throw data;

  return data;
}

// ==================== SUBMIT QUIZ API ====================

export async function submitQuizAttempt(attemptId) {
  const response = await fetch(
    `${API_BASE_URL}/quiz-attempts/${attemptId}/submit/`,
    {
      method: "POST",
      headers: getAuthHeaders(),
    },
  );

  const data = await response.json();
  if (!response.ok) throw data;

  return data;
}

// ==================== QUIZ RESULT APIs ====================

// Get quiz results
export async function getQuizResults(attemptId = null) {
  const params = new URLSearchParams();

  if (attemptId) {
    params.append("quiz_attempt_id", attemptId);
  }

  const query = params.toString();
  const url = `${API_BASE_URL}/quiz-results/${query ? `?${query}` : ""}`;

  const response = await fetch(url, {
    method: "GET",
    headers: getAuthHeaders(),
  });

  const data = await response.json();
  if (!response.ok) throw data;

  return data;
}

// Get a specific quiz result
export async function getQuizResultById(resultId) {
  const response = await fetch(`${API_BASE_URL}/quiz-results/${resultId}/`, {
    method: "GET",
    headers: getAuthHeaders(),
  });

  const data = await response.json();
  if (!response.ok) throw data;

  return data;
}
