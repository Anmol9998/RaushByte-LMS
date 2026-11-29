import { useEffect, useState } from "react";
import {
  ArrowLeft,
  Plus,
  Pencil,
  Trash2,
  X,
  CheckCircle,
  Circle,
} from "lucide-react";

import {
  getOptions,
  createOption,
  updateOption,
  deleteOption,
} from "../../services/modules/quizzes.service";

import "./OptionManagement.css";

function OptionManagement({ questionId, questionType, onBack }) {
  const [options, setOptions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const [showForm, setShowForm] = useState(false);
  const [editingOption, setEditingOption] = useState(null);

  const initialForm = {
    option_text: "",
    is_correct: false,
    order: 1,
    is_active: true,
  };

  const [formData, setFormData] = useState(initialForm);

  const isSingleChoice = questionType === "single_choice";
  const isTrueFalse = questionType === "true_false";

  const loadOptions = async () => {
    try {
      setLoading(true);
      setError("");

      const response = await getOptions(questionId);
      setOptions(Array.isArray(response) ? response : response.results || []);
    } catch (err) {
      console.error("Error loading options:", err);
      setError("Unable to load options. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const createTrueFalseOptions = async () => {
    try {
      setSaving(true);
      setError("");

      const existingOptions = options.map((option) =>
        option.option_text.trim().toLowerCase(),
      );

      const defaultOptions = ["True", "False"];

      for (const [index, optionText] of defaultOptions.entries()) {
        if (!existingOptions.includes(optionText.toLowerCase())) {
          await createOption({
            question: questionId,
            option_text: optionText,
            is_correct: false,
            order: index + 1,
            is_active: true,
          });
        }
      }

      await loadOptions();
    } catch (err) {
      console.error("Error creating True/False options:", err);
      setError("Unable to create True/False options.");
    } finally {
      setSaving(false);
    }
  };

  useEffect(() => {
    loadOptions();
  }, [questionId]);

  const openCreateForm = () => {
    setEditingOption(null);
    setFormData({
      ...initialForm,
      order: options.length + 1,
    });
    setShowForm(true);
    setError("");
  };

  const openEditForm = (option) => {
    setEditingOption(option);
    setFormData({
      option_text: option.option_text,
      is_correct: option.is_correct,
      order: option.order,
      is_active: option.is_active,
    });
    setShowForm(true);
    setError("");
  };

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;

    setFormData((prev) => ({
      ...prev,
      [name]:
        type === "checkbox"
          ? checked
          : name === "order"
            ? Number(value)
            : value,
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!formData.option_text.trim()) {
      setError("Please enter option text.");
      return;
    }

    try {
      setSaving(true);
      setError("");

      const payload = {
        question: questionId,
        option_text: formData.option_text.trim(),
        is_correct: formData.is_correct,
        order: formData.order,
        is_active: formData.is_active,
      };

      // For single-choice questions, clear other correct answers first.
      if ((isSingleChoice || isTrueFalse) && payload.is_correct) {
        for (const option of options) {
          if (
            option.is_correct &&
            (!editingOption || option.id !== editingOption.id)
          ) {
            await updateOption(option.id, {
              is_correct: false,
            });
          }
        }
      }

      if (editingOption) {
        await updateOption(editingOption.id, payload);
      } else {
        await createOption(payload);
      }

      setShowForm(false);
      setEditingOption(null);
      setFormData(initialForm);

      await loadOptions();
    } catch (err) {
      console.error("Error saving option:", err);
      setError(
        err?.detail ||
          err?.message ||
          "Unable to save option. Please try again.",
      );
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (optionId) => {
    if (!window.confirm("Are you sure you want to delete this option?")) {
      return;
    }

    try {
      setError("");
      await deleteOption(optionId);
      await loadOptions();
    } catch (err) {
      console.error("Error deleting option:", err);
      setError("Unable to delete option. Please try again.");
    }
  };

  const handleCorrectChange = (optionId, checked) => {
    setOptions((prev) =>
      prev.map((option) => {
        if (isSingleChoice || isTrueFalse) {
          return {
            ...option,
            is_correct: option.id === optionId ? checked : false,
          };
        }

        return option.id === optionId
          ? { ...option, is_correct: checked }
          : option;
      }),
    );
  };

  const saveCorrectAnswers = async () => {
    try {
      setSaving(true);
      setError("");

      for (const option of options) {
        await updateOption(option.id, {
          is_correct: option.is_correct,
        });
      }

      await loadOptions();
    } catch (err) {
      console.error("Error updating correct answers:", err);
      setError("Unable to update correct answers.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="option-management">
      <div className="option-management-header">
        <button className="option-back-btn" onClick={onBack}>
          <ArrowLeft size={18} />
          Back to Questions
        </button>

        <div className="option-heading">
          <div>
            <h1>Manage Options</h1>
            <p>Add and manage answer options for this question.</p>
          </div>

          <span className="option-type-badge">
            {questionType?.replaceAll("_", " ")}
          </span>
        </div>
      </div>

      {error && <div className="option-error">{error}</div>}

      <div className="option-toolbar">
        <div>
          <h2>Answer Options</h2>
          <p>{options.length} option(s) added</p>
        </div>

        {isTrueFalse ? (
          options.length < 2 && (
            <button
              className="option-primary-btn"
              onClick={createTrueFalseOptions}
              disabled={saving}
            >
              <Plus size={18} />
              {saving ? "Creating..." : "Add True / False Options"}
            </button>
          )
        ) : (
          <button className="option-primary-btn" onClick={openCreateForm}>
            <Plus size={18} />
            Add Option
          </button>
        )}
      </div>

      {loading ? (
        <p className="option-loading">Loading options...</p>
      ) : options.length === 0 ? (
        <div className="option-empty">
          <Circle size={36} />
          <h3>No options added yet</h3>
          <p>Add answer options for this question.</p>
        </div>
      ) : (
        <div className="option-list">
          {options.map((option) => (
            <div className="option-card" key={option.id}>
              <div className="option-card-content">
                <span className="option-order">{option.order}</span>

                <div className="option-text-content">
                  <h3>{option.option_text}</h3>
                  <div className="option-meta">
                    <span
                      className={
                        option.is_correct
                          ? "option-correct"
                          : "option-incorrect"
                      }
                    >
                      {option.is_correct
                        ? "Correct Answer"
                        : "Incorrect Answer"}
                    </span>

                    <span>{option.is_active ? "Active" : "Inactive"}</span>
                  </div>
                </div>
              </div>

              <div className="option-actions">
                <button
                  title="Edit option"
                  onClick={() => openEditForm(option)}
                >
                  <Pencil size={17} />
                </button>

                <button
                  title="Delete option"
                  className="option-delete-btn"
                  onClick={() => handleDelete(option.id)}
                >
                  <Trash2 size={17} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {options.length > 0 && (
        <div className="correct-answer-section">
          <div>
            <h3>Set Correct Answers</h3>
            <p>
              {isSingleChoice || isTrueFalse
                ? "Select one correct answer."
                : "Select all correct answers."}
            </p>
          </div>

          <div className="correct-answer-list">
            {options.map((option) => (
              <label key={option.id}>
                <input
                  type={isSingleChoice || isTrueFalse ? "radio" : "checkbox"}
                  name="correctAnswer"
                  checked={option.is_correct}
                  onChange={(e) =>
                    handleCorrectChange(option.id, e.target.checked)
                  }
                />
                {option.option_text}
              </label>
            ))}
          </div>

          <button
            className="option-save-correct-btn"
            onClick={saveCorrectAnswers}
            disabled={saving}
          >
            <CheckCircle size={17} />
            {saving ? "Saving..." : "Save Correct Answers"}
          </button>
        </div>
      )}

      {showForm && (
        <div className="option-modal-overlay">
          <div className="option-modal">
            <div className="option-modal-header">
              <h2>{editingOption ? "Edit Option" : "Add Option"}</h2>

              <button onClick={() => setShowForm(false)} type="button">
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleSubmit}>
              <label>Option Text</label>
              <input
                type="text"
                name="option_text"
                value={formData.option_text}
                onChange={handleChange}
                placeholder="Enter answer option"
                required
              />

              <label>Display Order</label>
              <input
                type="number"
                name="order"
                min="1"
                value={formData.order}
                onChange={handleChange}
                required
              />

              <label className="option-checkbox-label">
                <input
                  type="checkbox"
                  name="is_correct"
                  checked={formData.is_correct}
                  onChange={handleChange}
                />
                Mark as correct answer
              </label>

              <label className="option-checkbox-label">
                <input
                  type="checkbox"
                  name="is_active"
                  checked={formData.is_active}
                  onChange={handleChange}
                />
                Active
              </label>

              <div className="option-modal-actions">
                <button
                  type="button"
                  className="option-cancel-btn"
                  onClick={() => setShowForm(false)}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="option-primary-btn"
                  disabled={saving}
                >
                  {saving
                    ? "Saving..."
                    : editingOption
                      ? "Update Option"
                      : "Add Option"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default OptionManagement;
