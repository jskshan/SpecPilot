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
  diagnostics?: TaskDiagnosticsRecord | null;
};

export type TaskScanSummaryRecord = {
  solution_count: number;
  project_count: number;
  test_project_count: number;
  config_file_count: number;
  namespace_sample_count: number;
  legacy_desktop_project_count: number;
  primary_project_paths: string[];
  legacy_desktop_project_paths: string[];
  solution_paths: string[];
  config_files: string[];
  config_kinds: string[];
  project_types: string[];
};

export type TaskDiagnosticsRecord = {
  generated_at: string | null;
  extension_version: string | null;
  scan_summary: TaskScanSummaryRecord | null;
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

export type TaskDiagnosticsView = {
  extensionVersion: string;
  generatedAt: string;
  legacyDesktopProjects: string[];
  configKinds: string[];
  configFiles: string[];
};
