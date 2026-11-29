import { useEffect, useState } from "react";
import {
  ArrowLeft,
  Plus,
  Pencil,
  Trash2,
  X,
  ClipboardList,
} from "lucide-react";

import "./QuizQuestions.css";

import {
  getQuizById,
  getQuestions,
  createQuestion,
  updateQuestion,
  deleteQuestion,
} from "../../services/modules/quizzes.service";

function QuizQuestions({ quizId, onBack, onManageOptions }) {
  const [quiz, setQuiz] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [showForm, setShowForm] = useState(false);
  const [saving, setSaving] = useState(false);
  const [editingQuestion, setEditingQuestion] = useState(null);

  const [questionForm, setQuestionForm] = useState({
    question_text: "",
    question_type: "single_choice",
    marks: 1,
    order: 1,
    is_active: true,
  });

  async function loadQuestions() {
    try {
      setLoading(true);
      setError("");

      const [quizData, questionData] = await Promise.all([
        getQuizById(quizId),
        getQuestions(quizId),
      ]);

      setQuiz(quizData);

      const allQuestions = Array.isArray(questionData)
        ? questionData
        : questionData.results || [];

      setQuestions(allQuestions);
    } catch (err) {
      console.error("Question loading error:", err);
      setError("Unable to load questions. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadQuestions();
  }, [quizId]);

  function resetForm() {
    setQuestionForm({
      question_text: "",
      question_type: "single_choice",
      marks: 1,
      order:
        questions.length > 0
          ? Math.max(...questions.map((q) => q.order || 0)) + 1
          : 1,
      is_active: true,
    });

    setEditingQuestion(null);
    setShowForm(false);
  }

  function handleFormChange(event) {
    const { name, value, type, checked } = event.target;

    setQuestionForm((previous) => ({
      ...previous,
      [name]:
        type === "checkbox"
          ? checked
          : type === "number"
            ? Number(value)
            : value,
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();

    if (!questionForm.question_text.trim()) {
      alert("Please enter a question.");
      return;
    }

    try {
      setSaving(true);

      const questionData = {
        quiz: quizId,
        question_text: questionForm.question_text.trim(),
        question_type: questionForm.question_type,
        marks: questionForm.marks,
        order: questionForm.order,
        is_active: questionForm.is_active,
      };

      if (editingQuestion) {
        await updateQuestion(editingQuestion.id, questionData);
        alert("Question updated successfully!");
      } else {
        await createQuestion(questionData);
        alert("Question created successfully!");
      }

      resetForm();
      await loadQuestions();
    } catch (err) {
      console.error("Question save error:", err);
      alert(
        err?.detail ||
          err?.order?.[0] ||
          "Unable to save question. Please check the console.",
      );
    } finally {
      setSaving(false);
    }
  }

  function handleEdit(question) {
    setEditingQuestion(question);

    setQuestionForm({
      question_text: question.question_text || "",
      question_type: question.question_type || "single_choice",
      marks: question.marks ?? 1,
      order: question.order ?? 1,
      is_active: question.is_active ?? true,
    });

    setShowForm(true);
  }

  async function handleDelete(question) {
    const confirmed = window.confirm(
      `Are you sure you want to delete this question?`,
    );

    if (!confirmed) return;

    try {
      await deleteQuestion(question.id);

      setQuestions((previous) =>
        previous.filter((item) => String(item.id) !== String(question.id)),
      );
    } catch (err) {
      console.error("Question deletion error:", err);
      alert("Unable to delete question. Please try again.");
    }
  }

  return (
    <div className="quiz-questions">
      <button type="button" className="questions-back-button" onClick={onBack}>
        <ArrowLeft size={17} />
        Back to Quizzes
      </button>

      <div className="questions-heading">
        <div>
          <p>QUIZ QUESTIONS</p>
          <h1>{quiz?.title || "Question Management"}</h1>
          <span>Create and manage questions for this quiz.</span>
        </div>

        <button
          type="button"
          onClick={() => {
            resetForm();
            setShowForm(true);
          }}
        >
          <Plus size={17} />
          Add Question
        </button>
      </div>

      {showForm && (
        <div className="question-form">
          <div className="question-form-heading">
            <h2>{editingQuestion ? "Edit Question" : "Create Question"}</h2>

            <button type="button" onClick={resetForm} disabled={saving}>
              <X size={19} />
            </button>
          </div>

          <form onSubmit={handleSubmit}>
            <label>
              Question
              <textarea
                name="question_text"
                value={questionForm.question_text}
                onChange={handleFormChange}
                placeholder="Enter your question..."
                rows={4}
                required
              />
            </label>

            <label>
              Question Type
              <select
                name="question_type"
                value={questionForm.question_type}
                onChange={handleFormChange}
              >
                <option value="single_choice">Single Choice</option>
                <option value="multiple_choice">Multiple Choice</option>
                <option value="true_false">True / False</option>
              </select>
            </label>

            <div className="question-form-row">
              <label>
                Marks
                <input
                  type="number"
                  name="marks"
                  min="1"
                  value={questionForm.marks}
                  onChange={handleFormChange}
                  required
                />
              </label>

              <label>
                Display Order
                <input
                  type="number"
                  name="order"
                  min="1"
                  value={questionForm.order}
                  onChange={handleFormChange}
                  required
                />
              </label>
            </div>

            <label className="question-active-toggle">
              <input
                type="checkbox"
                name="is_active"
                checked={questionForm.is_active}
                onChange={handleFormChange}
              />
              Active Question
            </label>

            <div className="question-form-actions">
              <button type="submit" disabled={saving}>
                {saving
                  ? "Saving..."
                  : editingQuestion
                    ? "Update Question"
                    : "Create Question"}
              </button>

              <button type="button" onClick={resetForm} disabled={saving}>
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

      <div className="questions-list">
        {loading ? (
          <p>Loading questions...</p>
        ) : error ? (
          <p>{error}</p>
        ) : questions.length === 0 ? (
          <div className="questions-empty-state">
            <ClipboardList size={38} />
            <h2>No questions added yet</h2>
            <p>Add your first question to this quiz.</p>
          </div>
        ) : (
          questions.map((question) => (
            <div className="question-card" key={question.id}>
              <div className="question-card-info">
                <span className="question-order">
                  Question {question.order}
                </span>

                <h3>{question.question_text}</h3>

                <div className="question-meta">
                  <span>{question.question_type.replace("_", " ")}</span>
                  <span>{question.marks} Marks</span>
                  <span>{question.is_active ? "Active" : "Inactive"}</span>
                </div>
              </div>

              <div className="question-card-actions">
                <button
                  type="button"
                  onClick={() =>
                    onManageOptions(question.id, question.question_type)
                  }
                >
                  <ClipboardList size={16} />
                  Manage Options
                </button>

                <button type="button" onClick={() => handleEdit(question)}>
                  <Pencil size={16} />
                  Edit
                </button>

                <button type="button" onClick={() => handleDelete(question)}>
                  <Trash2 size={16} />
                  Delete
                </button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

export default QuizQuestions;
