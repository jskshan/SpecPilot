import { mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import * as path from 'node:path';
import * as vscode from 'vscode';

export type SpecTaskPayload = {
  taskId: string;
  title: string;
  request: string;
  targetBranch?: string;
};

export type SpecArtifactResult = {
  kind: string;
  filePath: string;
};

export type SpecTaskResult = {
  taskId: string;
  outputDirectory: string;
  artifacts: SpecArtifactResult[];
};

const artifactDefinitions = [
  { kind: 'change-request', filename: '01-change-request.md' },
  { kind: 'impact-analysis', filename: '02-impact-analysis.md' },
  { kind: 'change-spec', filename: '03-change-spec.md' },
  { kind: 'validation-checklist', filename: '04-validation-checklist.md' },
  { kind: 'gitlab-delivery', filename: '05-gitlab-delivery.md' },
] as const;

function createArtifactContent(taskId: string, title: string, request: string, targetBranch: string) {
  return {
    '01-change-request.md': `# Change Request\n\n- Task ID: ${taskId}\n- Title: ${title}\n\n## Original User Request\n\n${request}\n`,
    '02-impact-analysis.md': `# Impact Analysis\n\n## Scope Summary\n\nDocument expected impact for ${title}.\n\n## Affected C# Solution Areas\n\n- Solution files\n- Projects\n- Namespaces\n- DTOs\n- Data access\n`,
    '03-change-spec.md': `# Change Spec\n\n## Objective\n\nDefine the approved design for ${title}.\n\n## Functional Requirements\n\n- Capture the requested behavior\n\n## Target Branch\n\n- ${targetBranch}\n`,
    '04-validation-checklist.md': `# Validation Checklist\n\n- Request preserved\n- Impact assessed\n- Interface changes explicit\n- Risks identified\n`,
    '05-gitlab-delivery.md': `# GitLab Delivery\n\n- Task ID: ${taskId}\n- Suggested Branch: spec/${taskId}\n- Delivery Status: Draft\n`,
  };
}

function getBridgeDirectory(workspacePath: string) {
  return path.join(workspacePath, '.specpilot');
}

export async function loadPendingTaskRequest(workspacePath: string): Promise<SpecTaskPayload | null> {
  const requestPath = path.join(getBridgeDirectory(workspacePath), 'pending-task.json');

  try {
    const rawContent = await readFile(requestPath, 'utf8');
    const parsed = JSON.parse(rawContent) as Partial<SpecTaskPayload>;
    if (!parsed.taskId || !parsed.title || !parsed.request) {
      return null;
    }

    return {
      taskId: parsed.taskId,
      title: parsed.title,
      request: parsed.request,
      targetBranch: parsed.targetBranch,
    };
  } catch {
    return null;
  }
}

export async function writeTaskResult(workspacePath: string, result: SpecTaskResult): Promise<void> {
  const bridgeDirectory = getBridgeDirectory(workspacePath);
  await mkdir(bridgeDirectory, { recursive: true });
  await writeFile(
    path.join(bridgeDirectory, `result-${result.taskId}.json`),
    JSON.stringify(result, null, 2),
    'utf8',
  );
}

export async function clearPendingTaskRequest(workspacePath: string): Promise<void> {
  const requestPath = path.join(getBridgeDirectory(workspacePath), 'pending-task.json');
  await rm(requestPath, { force: true });
}

export async function runSpecTask(initialPayload?: SpecTaskPayload): Promise<SpecTaskResult | void> {
  const workspaceFolder = vscode.workspace.workspaceFolders?.[0];
  if (!workspaceFolder) {
    void vscode.window.showErrorMessage('Open a workspace before running SpecPilot.');
    return;
  }

  const payload = initialPayload ?? (await (async (): Promise<SpecTaskPayload | undefined> => {
    const taskId = await vscode.window.showInputBox({
      prompt: 'Task ID',
      value: 'task-0001',
    });
    if (!taskId) {
      return undefined;
    }

    const title = await vscode.window.showInputBox({
      prompt: 'Change title',
      value: 'Add audit trail to profile updates',
    });
    if (!title) {
      return undefined;
    }

    const request = await vscode.window.showInputBox({
      prompt: 'Original request',
      value: 'Generate a spec package for the requested C# change.',
    });
    if (!request) {
      return undefined;
    }

    return {
      taskId,
      title,
      request,
      targetBranch: `spec/${taskId}`,
    };
  })());

  if (!payload) {
    return;
  }

  const targetBranch = payload.targetBranch ?? `spec/${payload.taskId}`;
  const outputDirectory = path.join(workspaceFolder.uri.fsPath, 'specs', 'changes', payload.taskId);
  await mkdir(outputDirectory, { recursive: true });

  const artifacts = createArtifactContent(payload.taskId, payload.title, payload.request, targetBranch);
  await Promise.all(
    Object.entries(artifacts).map(([filename, content]) =>
      writeFile(path.join(outputDirectory, filename), content, 'utf8'),
    ),
  );

  const result: SpecTaskResult = {
    taskId: payload.taskId,
    outputDirectory,
    artifacts: artifactDefinitions.map((artifact) => ({
      kind: artifact.kind,
      filePath: path.join(outputDirectory, artifact.filename),
    })),
  };

  void vscode.window.showInformationMessage(`Spec package created at ${outputDirectory}`);
  return result;
}
