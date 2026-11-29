import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import {
  getQuizById,
  getQuestions,
  getOptions,
  getQuizAttempts,
  startQuizAttempt,
  getStudentAnswers,
  saveStudentAnswer,
  updateStudentAnswer,
  submitQuizAttempt,
  getQuizResults,
} from "../../services/modules/quizzes.service";

import {
  ArrowLeft,
  CheckCircle,
  Circle,
  Clock,
  Save,
  Send,
  AlertCircle,
} from "lucide-react";

import "./TakeQuiz.css";

const getList = (data) => (Array.isArray(data) ? data : data?.results || []);

function TakeQuiz() {
  const { quizId } = useParams();
  const navigate = useNavigate();

  const [quiz, setQuiz] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [optionsByQuestion, setOptionsByQuestion] = useState({});
  const [answers, setAnswers] = useState({});
  const [answerRecords, setAnswerRecords] = useState({});

  const [attempt, setAttempt] = useState(null);
  const [result, setResult] = useState(null);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  // Load quiz and start or resume the student's attempt
  useEffect(() => {
    let isMounted = true;

    async function loadQuiz() {
      try {
        setLoading(true);
        setError("");

        const quizData = await getQuizById(quizId);
        const questionData = await getQuestions(quizId);

        const questionList = getList(questionData).filter(
          (question) => question.is_active !== false,
        );

        const optionEntries = await Promise.all(
          questionList.map(async (question) => {
            const optionData = await getOptions(question.id);

            return [
              String(question.id),
              getList(optionData).filter(
                (option) => option.is_active !== false,
              ),
            ];
          }),
        );

        if (!isMounted) return;

        setQuiz(quizData);
        setQuestions(questionList);
        setOptionsByQuestion(Object.fromEntries(optionEntries));

        // Find an existing attempt before creating a new one
        const attemptData = await getQuizAttempts(quizId);
        const existingAttempts = getList(attemptData);

        let currentAttempt = existingAttempts.find(
          (item) => String(item.quiz?.id ?? item.quiz) === String(quizId),
        );

        if (!currentAttempt) {
          currentAttempt = await startQuizAttempt(quizId);
        }

        if (!isMounted) return;

        setAttempt(currentAttempt);

        // If already submitted, show the existing result
        if (currentAttempt.status === "submitted") {
          const resultData = await getQuizResults(currentAttempt.id);
          const resultList = getList(resultData);

          if (isMounted) {
            setResult(
              resultList.find(
                (item) =>
                  String(item.quiz_attempt?.id ?? item.quiz_attempt) ===
                  String(currentAttempt.id),
              ) ||
                resultList[0] ||
                null,
            );
          }

          return;
        }

        // Restore previously saved answers
        const savedAnswerData = await getStudentAnswers(currentAttempt.id);

        const savedAnswers = getList(savedAnswerData);

        const answerMap = {};
        const recordMap = {};

        savedAnswers.forEach((answer) => {
          const questionId = String(answer.question?.id ?? answer.question);

          answerMap[questionId] = (answer.selected_options || []).map(
            (option) => String(option.id ?? option),
          );

          recordMap[questionId] = answer;
        });

        if (isMounted) {
          setAnswers(answerMap);
          setAnswerRecords(recordMap);
        }
      } catch (err) {
        console.error("Failed to load quiz:", err);

        if (isMounted) {
          setError(
            err.detail ||
              err.message ||
              "Unable to load this quiz. Please try again.",
          );
        }
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    }

    loadQuiz();

    return () => {
      isMounted = false;
    };
  }, [quizId]);

  // Handle option selection
  const handleOptionChange = (question, optionId) => {
    const questionId = String(question.id);

    setMessage("");

    setAnswers((previous) => {
      const current = previous[questionId] || [];

      if (question.question_type === "multiple_choice") {
        const updated = current.includes(String(optionId))
          ? current.filter((id) => id !== String(optionId))
          : [...current, String(optionId)];

        return {
          ...previous,
          [questionId]: updated,
        };
      }

      return {
        ...previous,
        [questionId]: [String(optionId)],
      };
    });
  };

  // Save all selected answers
  const handleSaveAnswers = async () => {
    if (!attempt || attempt.status !== "in_progress") return;

    try {
      setSaving(true);
      setError("");
      setMessage("");

      const updatedRecords = { ...answerRecords };

      for (const question of questions) {
        const questionId = String(question.id);
        const selectedOptions = answers[questionId] || [];
        const existingRecord = updatedRecords[questionId];

        // Do not create empty answers
        if (!existingRecord && selectedOptions.length === 0) {
          continue;
        }

        const payload = {
          quiz_attempt: attempt.id,
          question: question.id,
          selected_options: selectedOptions,
        };

        const savedRecord = existingRecord
          ? await updateStudentAnswer(existingRecord.id, payload)
          : await saveStudentAnswer(payload);

        updatedRecords[questionId] = savedRecord;
      }

      setAnswerRecords(updatedRecords);
      setMessage("Your answers have been saved.");
    } catch (err) {
      console.error("Failed to save answers:", err);

      setError(err.detail || "Unable to save your answers. Please try again.");
    } finally {
      setSaving(false);
    }
  };

  // Save answers and submit the quiz
  const handleSubmitQuiz = async () => {
    if (!attempt || attempt.status !== "in_progress") return;

    const confirmed = window.confirm(
      "Are you sure you want to submit this quiz? You cannot change your answers afterwards.",
    );

    if (!confirmed) return;

    try {
      setSubmitting(true);
      setError("");
      setMessage("");

      // Save the latest selections before submitting
      const updatedRecords = { ...answerRecords };

      for (const question of questions) {
        const questionId = String(question.id);
        const selectedOptions = answers[questionId] || [];
        const existingRecord = updatedRecords[questionId];

        if (!existingRecord && selectedOptions.length === 0) {
          continue;
        }

        const payload = {
          quiz_attempt: attempt.id,
          question: question.id,
          selected_options: selectedOptions,
        };

        const savedRecord = existingRecord
          ? await updateStudentAnswer(existingRecord.id, payload)
          : await saveStudentAnswer(payload);

        updatedRecords[questionId] = savedRecord;
      }

      setAnswerRecords(updatedRecords);

      const submittedResult = await submitQuizAttempt(attempt.id);

      setAttempt((previous) => ({
        ...previous,
        status: "submitted",
      }));

      setResult(submittedResult);
    } catch (err) {
      console.error("Quiz submission failed:", err);

      setError(err.detail || "Unable to submit the quiz. Please try again.");
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <div className="take-quiz-status">Loading quiz...</div>;
  }

  if (error && !quiz) {
    return (
      <div className="take-quiz-status">
        <AlertCircle size={30} />
        <p>{error}</p>
        <button onClick={() => navigate(-1)}>Go Back</button>
      </div>
    );
  }

  // Submitted quiz result
  if (result) {
    return (
      <section className="take-quiz-page">
        <div className="quiz-result-card">
          <CheckCircle size={48} />

          <h1>Quiz Completed!</h1>

          <p className="quiz-result-score">
            {result.obtained_marks} / {result.total_marks}
          </p>

          <p>Percentage: {Number(result.percentage || 0).toFixed(2)}%</p>

          <h2
            className={
              result.status === "passed" ? "result-passed" : "result-failed"
            }
          >
            {result.status === "passed" ? "Passed" : "Failed"}
          </h2>

          <div className="quiz-result-stats">
            <div>
              <strong>{result.total_questions}</strong>
              <span>Total Questions</span>
            </div>

            <div>
              <strong>{result.correct_answers}</strong>
              <span>Correct</span>
            </div>

            <div>
              <strong>{result.wrong_answers}</strong>
              <span>Wrong</span>
            </div>
          </div>

          <button onClick={() => navigate(-1)}>Back to Course</button>
        </div>
      </section>
    );
  }

  if (!quiz || !attempt) {
    return (
      <div className="take-quiz-status">Quiz information is unavailable.</div>
    );
  }

  const answeredCount = questions.filter(
    (question) => (answers[String(question.id)] || []).length > 0,
  ).length;

  return (
    <section className="take-quiz-page">
      <button className="quiz-back-button" onClick={() => navigate(-1)}>
        <ArrowLeft size={18} />
        Back to Course
      </button>

      <div className="take-quiz-header">
        <div>
          <span className="quiz-label">MODULE QUIZ</span>
          <h1>{quiz.title}</h1>

          {quiz.description && <p>{quiz.description}</p>}
        </div>

        <div className="quiz-meta">
          <span>
            <Circle size={15} />
            {questions.length} Questions
          </span>

          <span>
            <Clock size={15} />
            {quiz.duration_minutes} Minutes
          </span>

          <span>{quiz.total_marks} Marks</span>
        </div>
      </div>

      <div className="quiz-progress-section">
        <div className="quiz-progress-text">
          <span>Progress</span>
          <strong>
            {answeredCount} / {questions.length} Answered
          </strong>
        </div>

        <div className="quiz-progress-track">
          <div
            className="quiz-progress-fill"
            style={{
              width: `${
                questions.length ? (answeredCount / questions.length) * 100 : 0
              }%`,
            }}
          />
        </div>
      </div>

      {error && (
        <p className="quiz-error-message" role="alert">
          {error}
        </p>
      )}

      {message && (
        <p className="quiz-success-message" role="status">
          {message}
        </p>
      )}

      <div className="quiz-questions">
        {questions.map((question, index) => {
          const questionId = String(question.id);
          const questionOptions = optionsByQuestion[questionId] || [];
          const selectedOptions = answers[questionId] || [];

          const isMultiple = question.question_type === "multiple_choice";

          return (
            <article className="quiz-question-card" key={question.id}>
              <div className="quiz-question-heading">
                <span>Question {index + 1}</span>
                <span>{question.marks} Marks</span>
              </div>

              <h3>{question.question_text}</h3>

              <p className="quiz-question-type">
                {isMultiple
                  ? "Select all correct options"
                  : "Select one option"}
              </p>

              <div className="quiz-options">
                {questionOptions.map((option) => {
                  const isSelected = selectedOptions.includes(
                    String(option.id),
                  );

                  return (
                    <label
                      className={`quiz-option ${isSelected ? "selected" : ""}`}
                      key={option.id}
                    >
                      <input
                        type={isMultiple ? "checkbox" : "radio"}
                        name={`question-${questionId}`}
                        checked={isSelected}
                        onChange={() => handleOptionChange(question, option.id)}
                      />

                      <span className="quiz-option-indicator">
                        {isSelected ? (
                          <CheckCircle size={19} />
                        ) : (
                          <Circle size={19} />
                        )}
                      </span>

                      <span>{option.option_text}</span>
                    </label>
                  );
                })}

                {questionOptions.length === 0 && (
                  <p>No options are available for this question.</p>
                )}
              </div>
            </article>
          );
        })}
      </div>

      <div className="quiz-actions">
        <button
          className="quiz-save-button"
          onClick={handleSaveAnswers}
          disabled={saving || submitting}
        >
          <Save size={17} />
          {saving ? "Saving..." : "Save Answers"}
        </button>

        <button
          className="quiz-submit-button"
          onClick={handleSubmitQuiz}
          disabled={saving || submitting}
        >
          <Send size={17} />
          {submitting ? "Submitting..." : "Submit Quiz"}
        </button>
      </div>
    </section>
  );
}

export default TakeQuiz;
