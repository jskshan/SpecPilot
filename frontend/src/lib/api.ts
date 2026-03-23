import type {
  AgentProfileRecord,
  ArtifactContentRecord,
  ArtifactRecord,
  ProjectDraft,
  ProjectRecord,
  TaskRecord,
  TaskSubmission,
} from './types';

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000';

export async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${apiBaseUrl}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!response.ok) {
    throw new Error(`Request failed with status ${response.status}`);
  }

  return (await response.json()) as T;
}

export function listProjects(): Promise<ProjectRecord[]> {
  return fetchJson<ProjectRecord[]>('/projects');
}

export function listAgentProfiles(): Promise<AgentProfileRecord[]> {
  return fetchJson<AgentProfileRecord[]>('/agent/profiles');
}

export function createProject(payload: ProjectDraft): Promise<ProjectRecord> {
  return fetchJson<ProjectRecord>('/projects', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function listTasks(): Promise<TaskRecord[]> {
  return fetchJson<TaskRecord[]>('/tasks');
}

export function createTask(payload: TaskSubmission): Promise<TaskRecord> {
  return fetchJson<TaskRecord>('/tasks', {
    method: 'POST',
    body: JSON.stringify({
      project_id: payload.projectId,
      title: payload.title,
      raw_request: payload.rawRequest,
      target_branch: payload.targetBranch || null,
    }),
  });
}

export function getTask(taskId: string): Promise<TaskRecord> {
  return fetchJson<TaskRecord>(`/tasks/${taskId}`);
}

export function listArtifacts(taskId: string): Promise<ArtifactRecord[]> {
  return fetchJson<ArtifactRecord[]>(`/tasks/${taskId}/artifacts`);
}

export function getArtifactContent(taskId: string, artifactId: string): Promise<ArtifactContentRecord> {
  return fetchJson<ArtifactContentRecord>(`/tasks/${taskId}/artifacts/${artifactId}`);
}
