import { useEffect, useState } from 'react';
import { ArtifactPreview } from '../features/artifacts/ArtifactPreview';
import { RequestComposer } from '../features/chat/RequestComposer';
import { TaskList } from '../features/tasks/TaskList';
import {
  createTask,
  getArtifactContent,
  listAgentProfiles,
  getTask,
  listArtifacts,
  listProjects,
  listTasks,
} from '../lib/api';
import type {
  AgentProfileRecord,
  ArtifactView,
  ProjectRecord,
  TaskRecord,
  TaskDiagnosticsView,
  TaskSubmission,
  TaskView,
} from '../lib/types';

function formatSyncTime() {
  return new Date().toLocaleString();
}

function sortProjectsByDefaultProfile(projects: ProjectRecord[], profiles: AgentProfileRecord[]): ProjectRecord[] {
  const defaultProfile = profiles.find((profile) => profile.default_for_frontend) ?? profiles[0];
  if (!defaultProfile) {
    return projects;
  }

  return [...projects].sort((left, right) => {
    if (left.gitlab_project_id === defaultProfile.project.gitlab_project_id) {
      return -1;
    }
    if (right.gitlab_project_id === defaultProfile.project.gitlab_project_id) {
      return 1;
    }
    return left.name.localeCompare(right.name);
  });
}

function mapTaskToView(task: TaskRecord, projects: ProjectRecord[]): TaskView {
  const projectName = projects.find((project) => project.id === task.project_id)?.name ?? task.project_id;

  return {
    id: task.id,
    title: task.title,
    projectName,
    state: task.state,
    branchName: task.target_branch,
    updatedAt: formatSyncTime(),
    artifactCount: task.artifact_count,
  };
}

function mapDiagnostics(task: TaskRecord): TaskDiagnosticsView | null {
  const scanSummary = task.diagnostics?.scan_summary;
  if (!task.diagnostics || !scanSummary) {
    return null;
  }

  return {
    extensionVersion: task.diagnostics.extension_version ?? 'unknown',
    generatedAt: task.diagnostics.generated_at ? new Date(task.diagnostics.generated_at).toLocaleString() : 'unknown',
    generatorMode: task.diagnostics.generator_mode ?? 'template',
    llmStatus: task.diagnostics.llm_status ?? 'disabled',
    llmModel: task.diagnostics.llm_model_used ?? 'n/a',
    llmTemperature: task.diagnostics.llm_temperature != null ? String(task.diagnostics.llm_temperature) : 'n/a',
    llmMaxTokens: task.diagnostics.llm_max_tokens != null ? String(task.diagnostics.llm_max_tokens) : 'n/a',
    llmErrorMessage: task.diagnostics.llm_error_message ?? '',
    legacyDesktopProjects: scanSummary.legacy_desktop_project_paths,
    configKinds: scanSummary.config_kinds,
    configFiles: scanSummary.config_files,
  };
}

export function App() {
  const [agentProfiles, setAgentProfiles] = useState<AgentProfileRecord[]>([]);
  const [projects, setProjects] = useState<ProjectRecord[]>([]);
  const [tasks, setTasks] = useState<TaskView[]>([]);
  const [artifacts, setArtifacts] = useState<ArtifactView[]>([]);
  const [diagnostics, setDiagnostics] = useState<TaskDiagnosticsView | null>(null);
  const [selectedTaskId, setSelectedTaskId] = useState<string>('');
  const [isBootstrapping, setIsBootstrapping] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [pageError, setPageError] = useState<string | null>(null);

  useEffect(() => {
    let isCancelled = false;

    const loadProjectsAndTasks = async () => {
      setIsBootstrapping(true);

      try {
        const [loadedProfiles, loadedProjects, loadedTasks] = await Promise.all([
          listAgentProfiles(),
          listProjects(),
          listTasks(),
        ]);
        const orderedProjects = sortProjectsByDefaultProfile(loadedProjects, loadedProfiles);

        if (isCancelled) {
          return;
        }

        setAgentProfiles(loadedProfiles);
        setProjects(orderedProjects);

        const mappedTasks = loadedTasks.map((task) => mapTaskToView(task, orderedProjects));
        setTasks(mappedTasks);
        setSelectedTaskId((current) => {
          if (current && mappedTasks.some((task) => task.id === current)) {
            return current;
          }

          return mappedTasks[0]?.id ?? '';
        });
        setPageError(null);
      } catch (error) {
        if (!isCancelled) {
          setPageError(error instanceof Error ? error.message : 'Failed to load backend data.');
        }
      } finally {
        if (!isCancelled) {
          setIsBootstrapping(false);
        }
      }
    };

    void loadProjectsAndTasks();

    return () => {
      isCancelled = true;
    };
  }, []);

  useEffect(() => {
    let isCancelled = false;

    const loadArtifacts = async () => {
      if (!selectedTaskId) {
        setArtifacts([]);
        setDiagnostics(null);
        return;
      }

      try {
        const [taskDetail, loadedArtifacts] = await Promise.all([
          getTask(selectedTaskId),
          listArtifacts(selectedTaskId),
        ]);
        const artifactContents = await Promise.all(
          loadedArtifacts.map((artifact) => getArtifactContent(selectedTaskId, artifact.id)),
        );
        if (!isCancelled) {
          setDiagnostics(mapDiagnostics(taskDetail));
          setArtifacts(
            artifactContents.map((artifact) => ({
              id: artifact.id,
              kind: artifact.kind,
              path: artifact.repo_relative_path,
              content: artifact.content,
            })),
          );
          setPageError(null);
        }
      } catch (error) {
        if (!isCancelled) {
          setDiagnostics(null);
          setPageError(error instanceof Error ? error.message : 'Failed to load artifact content.');
        }
      }
    };

    void loadArtifacts();

    return () => {
      isCancelled = true;
    };
  }, [selectedTaskId]);

  const handleSubmit = async (submission: TaskSubmission) => {
    setIsSubmitting(true);

    try {
      const createdTask = await createTask(submission);
      const nextTask = mapTaskToView(createdTask, projects);

      setTasks((current) => [nextTask, ...current]);
      setSelectedTaskId(createdTask.id);
      setPageError(null);
    } catch (error) {
      setPageError(error instanceof Error ? error.message : 'Failed to create task.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <main className="shell">
      <section className="hero">
        <p className="eyebrow">SpecPilot MVP</p>
        <h1>Plan-first change requests for C# repositories on GitLab</h1>
        <p className="summary">
          Capture a requirement, dispatch it to a local VS Code workflow, and review
          generated spec packages before implementation starts.
        </p>
        <div className="hero-meta">
          <span>{projects.length} project bindings</span>
          <span>{agentProfiles.length} agent profiles</span>
          <span>{tasks.length} backend tasks</span>
          <span>{isBootstrapping ? 'Syncing backend...' : 'Backend connected'}</span>
        </div>
      </section>

      {pageError ? <div className="status-banner error">{pageError}</div> : null}

      <section className="layout">
        <RequestComposer
          projects={projects}
          isSubmitting={isSubmitting}
          onSubmit={handleSubmit}
        />
        <TaskList
          tasks={tasks}
          selectedTaskId={selectedTaskId}
          onSelectTask={setSelectedTaskId}
        />
        <ArtifactPreview artifacts={artifacts} diagnostics={diagnostics} />
      </section>
    </main>
  );
}
