import { useEffect, useState, type FormEvent } from 'react';
import type { ProjectRecord, TaskSubmission } from '../../lib/types';

type RequestComposerProps = {
  projects: ProjectRecord[];
  isSubmitting: boolean;
  onSubmit: (submission: TaskSubmission) => Promise<void>;
};

const defaultSubmission: TaskSubmission = {
  projectId: '',
  title: '',
  rawRequest: '',
  targetBranch: '',
};

export function RequestComposer({ projects, isSubmitting, onSubmit }: RequestComposerProps) {
  const [form, setForm] = useState<TaskSubmission>(defaultSubmission);

  useEffect(() => {
    const hasCurrentProject = projects.some((project) => project.id === form.projectId);
    if (!hasCurrentProject && projects[0]) {
      setForm((current) => ({ ...current, projectId: projects[0].id }));
    }
  }, [form.projectId, projects]);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    if (!form.projectId || !form.title.trim() || !form.rawRequest.trim()) {
      return;
    }

    await onSubmit(form);
    setForm((current) => ({
      ...defaultSubmission,
      projectId: current.projectId,
    }));
  };

  return (
    <section className="panel">
      <h2>New Change Request</h2>
      <p>Use this form as the web entrypoint before handing the request to the local agent.</p>

      <form className="stack" onSubmit={handleSubmit}>
        <label className="field">
          <span>Project</span>
          <select
            value={form.projectId}
            onChange={(event) => setForm((current) => ({ ...current, projectId: event.target.value }))}
            disabled={projects.length === 0 || isSubmitting}
          >
            {projects.length === 0 ? (
              <option value="">Loading projects...</option>
            ) : (
              projects.map((project) => (
                <option key={project.id} value={project.id}>
                  {project.name}
                </option>
              ))
            )}
          </select>
        </label>

        <label className="field">
          <span>Request title</span>
          <input
            value={form.title}
            placeholder="Add audit history to user profile changes"
            disabled={isSubmitting}
            onChange={(event) => setForm((current) => ({ ...current, title: event.target.value }))}
          />
        </label>

        <label className="field">
          <span>Change request</span>
          <textarea
            value={form.rawRequest}
            placeholder="Describe the requested behavior, constraints, and expected outcome."
            disabled={isSubmitting}
            onChange={(event) => setForm((current) => ({ ...current, rawRequest: event.target.value }))}
          />
        </label>

        <label className="field">
          <span>Target branch hint</span>
          <input
            value={form.targetBranch}
            placeholder="spec/task-0002-audit-profile-updates"
            disabled={isSubmitting}
            onChange={(event) => setForm((current) => ({ ...current, targetBranch: event.target.value }))}
          />
        </label>

        <div className="button-row">
          <small>V1 submits one repo-scoped task at a time for review-first delivery.</small>
          <button className="primary" type="submit" disabled={projects.length === 0 || isSubmitting}>
            {isSubmitting ? 'Creating...' : 'Create task'}
          </button>
        </div>
      </form>
    </section>
  );
}
