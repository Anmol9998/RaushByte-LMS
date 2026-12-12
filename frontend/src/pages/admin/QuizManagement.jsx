import { useEffect, useState } from "react";
import {
  ArrowLeft,
  Plus,
  ClipboardList,
  Pencil,
  Trash2,
  X,
} from "lucide-react";

import "./QuizManagement.css";

import {
  getQuizzes,
  createQuiz,
  updateQuiz,
  deleteQuiz,
} from "../../services/modules/quizzes.service";

import { getModules } from "../../services/modules/courses.service";

function QuizManagement({ moduleId, onBack, onManageQuestions }) {
  const [module, setModule] = useState(null);
  const [quizzes, setQuizzes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [showForm, setShowForm] = useState(false);
  const [saving, setSaving] = useState(false);
  const [editingQuiz, setEditingQuiz] = useState(null);

  const [quizForm, setQuizForm] = useState({
    title: "",
    description: "",
    total_marks: 0,
    duration_minutes: 0,
    status: "draft",
    is_active: true,
  });

  // Load module and quizzes
  async function loadQuizzes() {
    try {
      setLoading(true);
      setError("");

      const [moduleData, quizData] = await Promise.all([
        getModules(),
        getQuizzes(moduleId),
      ]);

      const allModules = Array.isArray(moduleData)
        ? moduleData
        : moduleData.results || [];

      const selectedModule = allModules.find(
        (item) => String(item.id) === String(moduleId),
      );

      if (!selectedModule) {
        throw new Error("Module not found.");
      }

      setModule(selectedModule);

      const allQuizzes = Array.isArray(quizData)
        ? quizData
        : quizData.results || [];

      setQuizzes(allQuizzes);
    } catch (err) {
      console.error("Quiz loading error:", err);
      setError("Unable to load quizzes. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  // Reset form
  function resetForm() {
    setQuizForm({
      title: "",
      description: "",
      total_marks: 0,
      duration_minutes: 0,
      status: "draft",
      is_active: true,
    });

    setEditingQuiz(null);
    setShowForm(false);
  }

  // Handle form changes
  function handleFormChange(event) {
    const { name, value, type, checked } = event.target;

    setQuizForm((previous) => ({
      ...previous,
      [name]:
        type === "checkbox"
          ? checked
          : type === "number"
            ? Number(value)
            : value,
    }));
  }

  // Create or update quiz
  async function handleSubmit(event) {
    event.preventDefault();

    if (!quizForm.title.trim()) {
      alert("Please enter a quiz title.");
      return;
    }

    try {
      setSaving(true);

      const quizData = {
        module: moduleId,
        title: quizForm.title.trim(),
        description: quizForm.description.trim(),
        total_marks: quizForm.total_marks,
        duration_minutes: quizForm.duration_minutes,
        status: quizForm.status,
        is_active: quizForm.is_active,
      };

      let savedQuiz;

      if (editingQuiz) {
        savedQuiz = await updateQuiz(editingQuiz.id, quizData);

        setQuizzes((previous) =>
          previous.map((quiz) =>
            String(quiz.id) === String(editingQuiz.id) ? savedQuiz : quiz,
          ),
        );
      } else {
        savedQuiz = await createQuiz(quizData);
        setQuizzes((previous) => [savedQuiz, ...previous]);
      }

      resetForm();
      alert("Quiz saved successfully!");
    } catch (err) {
      console.error("Quiz save error:", err);
      alert(
        err?.detail ||
          err?.title?.[0] ||
          "Unable to save quiz. Please check the console.",
      );
    } finally {
      setSaving(false);
    }
  }

  // Edit quiz
  function handleEdit(quiz) {
    setEditingQuiz(quiz);

    setQuizForm({
      title: quiz.title || "",
      description: quiz.description || "",
      total_marks: quiz.total_marks ?? 0,
      duration_minutes: quiz.duration_minutes ?? 0,
      status: quiz.status || "draft",
      is_active: quiz.is_active ?? true,
    });

    setShowForm(true);
  }

  // Delete quiz
  async function handleDelete(quiz) {
    const confirmed = window.confirm(
      `Are you sure you want to delete "${quiz.title}"?`,
    );

    if (!confirmed) return;

    try {
      await deleteQuiz(quiz.id);

      setQuizzes((previous) =>
        previous.filter((item) => String(item.id) !== String(quiz.id)),
      );
    } catch (err) {
      console.error("Quiz deletion error:", err);
      alert("Unable to delete quiz. Please try again.");
    }
  }

  useEffect(() => {
    loadQuizzes();
  }, [moduleId]);

  return (
    <div className="quiz-management">
      <button type="button" className="quiz-back-button" onClick={onBack}>
        <ArrowLeft size={17} />
        Back to Modules
      </button>

      <div className="quiz-management-heading">
        <div>
          <p>MODULE ASSESSMENTS</p>
          <h1>{module?.title || "Quiz Management"}</h1>
          <span>Create and manage quizzes for this module.</span>
        </div>

        <button
          type="button"
          onClick={() => {
            resetForm();
            setShowForm(true);
          }}
        >
          <Plus size={17} />
          Add Quiz
        </button>
      </div>

      {/* Add / Edit Quiz Form */}
      {showForm && (
        <div className="quiz-form">
          <div className="quiz-form-heading">
            <h2>{editingQuiz ? "Edit Quiz" : "Create New Quiz"}</h2>

            <button
              type="button"
              onClick={resetForm}
              disabled={saving}
              title="Close form"
            >
              <X size={19} />
            </button>
          </div>

          <form onSubmit={handleSubmit}>
            <label>
              Quiz Title
              <input
                type="text"
                name="title"
                value={quizForm.title}
                onChange={handleFormChange}
                placeholder="e.g. HTML Fundamentals Quiz"
                maxLength={255}
                required
              />
            </label>

            <label>
              Description
              <textarea
                name="description"
                value={quizForm.description}
                onChange={handleFormChange}
                placeholder="Describe what this quiz covers..."
                rows={4}
              />
            </label>

            <div className="quiz-form-row">
              <label>
                Total Marks
                <input
                  type="number"
                  name="total_marks"
                  min="0"
                  value={quizForm.total_marks}
                  onChange={handleFormChange}
                  required
                />
              </label>

              <label>
                Duration (Minutes)
                <input
                  type="number"
                  name="duration_minutes"
                  min="0"
                  value={quizForm.duration_minutes}
                  onChange={handleFormChange}
                  required
                />
              </label>
            </div>

            <label>
              Quiz Status
              <select
                name="status"
                value={quizForm.status}
                onChange={handleFormChange}
              >
                <option value="draft">Draft</option>
                <option value="published">Published</option>
                <option value="closed">Closed</option>
              </select>
            </label>

            <label className="quiz-active-toggle">
              <input
                type="checkbox"
                name="is_active"
                checked={quizForm.is_active}
                onChange={handleFormChange}
              />
              Active Quiz
            </label>

            <div className="quiz-form-actions">
              <button type="submit" disabled={saving}>
                {saving
                  ? "Saving..."
                  : editingQuiz
                    ? "Update Quiz"
                    : "Create Quiz"}
              </button>

              <button type="button" onClick={resetForm} disabled={saving}>
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Quiz List */}
      <div className="quiz-list">
        {loading ? (
          <p>Loading quizzes...</p>
        ) : error ? (
          <p>{error}</p>
        ) : quizzes.length === 0 ? (
          <div className="quiz-empty-state">
            <ClipboardList size={38} />
            <h2>No quizzes added yet</h2>
            <p>Create your first quiz for this module.</p>
          </div>
        ) : (
          quizzes.map((quiz) => (
            <div className="quiz-card" key={quiz.id}>
              <div className="quiz-card-info">
                <span className={`quiz-status ${quiz.status}`}>
                  {quiz.status}
                </span>

                <h3>{quiz.title}</h3>

                <p>{quiz.description || "No description provided."}</p>

                <div className="quiz-meta">
                  <span>{quiz.total_marks} Marks</span>

                  <span>{quiz.duration_minutes} Minutes</span>

                  <span
                    className={quiz.is_active ? "quiz-active" : "quiz-inactive"}
                  >
                    {quiz.is_active ? "Active" : "Inactive"}
                  </span>
                </div>
              </div>

              <div className="quiz-card-actions">
                <button
                  type="button"
                  onClick={() => onManageQuestions(quiz.id)}
                  title="Manage questions"
                >
                  <ClipboardList size={16} />
                  Manage Questions
                </button>
                <button
                  type="button"
                  onClick={() => handleEdit(quiz)}
                  title="Edit quiz"
                >
                  <Pencil size={16} />
                  Edit
                </button>

                <button
                  type="button"
                  onClick={() => handleDelete(quiz)}
                  title="Delete quiz"
                >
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

export default QuizManagement;
