import * as vscode from 'vscode';
import {
  clearPendingTaskRequest,
  getPendingTaskRelativePath,
  loadPendingTaskRequest,
  runSpecTask,
  type SpecTaskPayload,
  type SpecTaskResult,
  writeTaskResult,
} from './commands/runSpecTask';

export function activate(context: vscode.ExtensionContext) {
  const workspaceFolder = vscode.workspace.workspaceFolders?.[0];
  const extensionVersion = String(context.extension.packageJSON.version ?? 'unknown');

  const executeTask = async (payload?: SpecTaskPayload): Promise<SpecTaskResult | void> => {
    const result = await runSpecTask(payload);
    if (!result) {
      return result;
    }

    return {
      ...result,
      extensionVersion,
    };
  };

  const disposable = vscode.commands.registerCommand('specpilot.runSpecTask', async (payload) => {
    await executeTask(payload);
  });

  context.subscriptions.push(disposable);

  if (!workspaceFolder) {
    return;
  }

  let isProcessingPendingTask = false;

  const processPendingTask = async () => {
    if (isProcessingPendingTask) {
      return;
    }

    isProcessingPendingTask = true;

    try {
      const request = await loadPendingTaskRequest(workspaceFolder.uri.fsPath);
      if (!request) {
        return;
      }

      const result = await executeTask(request);
      if (result) {
        await writeTaskResult(workspaceFolder.uri.fsPath, result);
      }
      await clearPendingTaskRequest(workspaceFolder.uri.fsPath);
    } catch (error) {
      void vscode.window.showErrorMessage(
        `SpecPilot failed to process pending task: ${error instanceof Error ? error.message : 'Unknown error'}`,
      );
    } finally {
      isProcessingPendingTask = false;
    }
  };

  const watcher = vscode.workspace.createFileSystemWatcher(
    new vscode.RelativePattern(workspaceFolder, getPendingTaskRelativePath()),
  );

  watcher.onDidCreate(() => {
    void processPendingTask();
  });

  watcher.onDidChange(() => {
    void processPendingTask();
  });

  context.subscriptions.push(watcher);

  void processPendingTask();
}

export function deactivate() {
  return undefined;
}
