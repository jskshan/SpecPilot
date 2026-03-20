export type TaskState =
  | 'Draft'
  | 'Queued'
  | 'Dispatching'
  | 'RunningPlan'
  | 'WritingArtifacts'
  | 'ReviewPending'
  | 'ApprovedForImplementation'
  | 'Failed';

export type ProjectRecord = {
  id: string;
  name: string;
  description: string;
  gitlab_project_id: string;
  repository_url: string;
  default_branch: string;
};

export type ProjectDraft = Omit<ProjectRecord, 'id'>;

export type TaskRecord = {
  id: string;
  project_id: string;
  title: string;
  raw_request: string;
  normalized_request: string;
  target_branch: string;
  state: TaskState;
  artifact_count: number;
};

export type ArtifactRecord = {
  id: string;
  task_id: string;
  kind: string;
  repo_relative_path: string;
};

export type ArtifactContentRecord = ArtifactRecord & {
  content: string;
};

export type TaskSubmission = {
  projectId: string;
  title: string;
  rawRequest: string;
  targetBranch: string;
};

export type TaskView = {
  id: string;
  title: string;
  projectName: string;
  state: TaskState;
  branchName: string;
  updatedAt: string;
  artifactCount: number;
};

export type ArtifactView = {
  id: string;
  kind: string;
  path: string;
  content: string;
};
