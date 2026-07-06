import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";

import PageHeader from "../components/PageHeader";
import { usePipelineActions } from "../hooks/usePipelineActions";
import { useToast } from "../hooks/useToast";
import { validatePipelineDraft } from "../utils/pipelineValidation";

const emptyTask = () => ({
  id: crypto.randomUUID(),
  name: "",
  description: "",
  estimated_duration: 2,
});

const emptyDependency = () => ({
  id: crypto.randomUUID(),
  task: "",
  depends_on: "",
});

function CreatePipelinePage() {
  const navigate = useNavigate();
  const { showToast } = useToast();
  const { createPipelineDraft } = usePipelineActions();
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({
    name: "",
    description: "",
    tasks: [emptyTask()],
    dependencies: [],
  });
  const [errors, setErrors] = useState({});

  const taskOptions = useMemo(
    () => form.tasks.map((task) => task.name.trim()).filter(Boolean),
    [form.tasks],
  );

  const updateTask = (taskId, field, value) => {
    setForm((currentForm) => ({
      ...currentForm,
      tasks: currentForm.tasks.map((task) =>
        task.id === taskId ? { ...task, [field]: value } : task,
      ),
    }));
  };

  const deleteTask = (taskId) => {
    setForm((currentForm) => {
      const deletedTaskName = currentForm.tasks.find((task) => task.id === taskId)?.name;
      return {
        ...currentForm,
        tasks: currentForm.tasks.filter((task) => task.id !== taskId),
        dependencies: currentForm.dependencies.filter(
          (dependency) =>
            dependency.task !== deletedTaskName && dependency.depends_on !== deletedTaskName,
        ),
      };
    });
  };

  const updateDependency = (dependencyId, field, value) => {
    setForm((currentForm) => ({
      ...currentForm,
      dependencies: currentForm.dependencies.map((dependency) =>
        dependency.id === dependencyId ? { ...dependency, [field]: value } : dependency,
      ),
    }));
  };

  const deleteDependency = (dependencyId) => {
    setForm((currentForm) => ({
      ...currentForm,
      dependencies: currentForm.dependencies.filter((dependency) => dependency.id !== dependencyId),
    }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    const validationErrors = validatePipelineDraft(form);
    setErrors(validationErrors);
    if (Object.keys(validationErrors).length > 0) {
      showToast({ type: "error", message: "Please fix the highlighted fields." });
      return;
    }

    const payload = {
      name: form.name.trim(),
      description: form.description.trim(),
      tasks: form.tasks.map((task, index) => ({
        name: task.name.trim(),
        description: task.description.trim(),
        estimated_duration: Number(task.estimated_duration || 0),
        execution_order: index + 1,
      })),
      dependencies: form.dependencies.map((dependency) => ({
        task: dependency.task,
        depends_on: dependency.depends_on,
      })),
    };

    setSubmitting(true);
    try {
      const pipeline = await createPipelineDraft(payload);
      showToast({ type: "success", message: "Pipeline created successfully." });
      navigate(`/pipelines/${pipeline.id}`);
    } catch (error) {
      setErrors(error.errors || {});
      showToast({ type: "error", message: error.message });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="page-stack">
      <PageHeader title="Create Pipeline" description="Define tasks and dependencies for a workflow DAG." />

      <form className="form-grid" onSubmit={handleSubmit}>
        <section className="panel form-section">
          <h2>Pipeline Information</h2>
          <label>
            <span>Name</span>
            <input
              value={form.name}
              onChange={(event) => setForm({ ...form, name: event.target.value })}
              placeholder="Deployment Pipeline"
            />
            {errors.name ? <small className="field-error">{errors.name}</small> : null}
          </label>
          <label>
            <span>Description</span>
            <textarea
              value={form.description}
              onChange={(event) => setForm({ ...form, description: event.target.value })}
              placeholder="Release workflow for application deployments"
              rows="4"
            />
          </label>
        </section>

        <section className="panel form-section">
          <div className="panel-header">
            <h2>Tasks</h2>
            <button type="button" className="secondary-button" onClick={() => setForm({ ...form, tasks: [...form.tasks, emptyTask()] })}>
              Add Task
            </button>
          </div>
          {errors.tasks ? <p className="field-error">{errors.tasks}</p> : null}
          <div className="task-form-list">
            {form.tasks.map((task, index) => (
              <div className="task-form-row" key={task.id}>
                <span className="task-index">{index + 1}</span>
                <label>
                  <span>Task Name</span>
                  <input value={task.name} onChange={(event) => updateTask(task.id, "name", event.target.value)} />
                </label>
                <label>
                  <span>Duration (seconds)</span>
                  <input
                    type="number"
                    min="0"
                    value={task.estimated_duration}
                    onChange={(event) => updateTask(task.id, "estimated_duration", event.target.value)}
                  />
                </label>
                <button type="button" className="danger-button" onClick={() => deleteTask(task.id)} disabled={form.tasks.length === 1}>
                  Delete
                </button>
              </div>
            ))}
          </div>
        </section>

        <section className="panel form-section">
          <div className="panel-header">
            <h2>Dependencies</h2>
            <button type="button" className="secondary-button" onClick={() => setForm({ ...form, dependencies: [...form.dependencies, emptyDependency()] })}>
              Add Dependency
            </button>
          </div>
          {errors.dependencies ? <p className="field-error">{errors.dependencies}</p> : null}
          {!form.dependencies.length ? <p className="muted">No dependencies defined.</p> : null}
          <div className="dependency-list">
            {form.dependencies.map((dependency) => (
              <div className="dependency-row" key={dependency.id}>
                <label>
                  <span>Task</span>
                  <select value={dependency.task} onChange={(event) => updateDependency(dependency.id, "task", event.target.value)}>
                    <option value="">Select task</option>
                    {taskOptions.map((taskName) => <option key={taskName} value={taskName}>{taskName}</option>)}
                  </select>
                </label>
                <label>
                  <span>Depends On</span>
                  <select value={dependency.depends_on} onChange={(event) => updateDependency(dependency.id, "depends_on", event.target.value)}>
                    <option value="">Select dependency</option>
                    {taskOptions.map((taskName) => <option key={taskName} value={taskName}>{taskName}</option>)}
                  </select>
                </label>
                <button type="button" className="danger-button" onClick={() => deleteDependency(dependency.id)}>
                  Delete
                </button>
              </div>
            ))}
          </div>
        </section>

        <div className="form-actions">
          <button type="submit" className="primary-button" disabled={submitting}>
            {submitting ? "Creating..." : "Create Pipeline"}
          </button>
        </div>
      </form>
    </div>
  );
}

export default CreatePipelinePage;
