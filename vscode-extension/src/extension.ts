import * as vscode from 'vscode';
import {
  clearPendingTaskRequest,
  loadPendingTaskRequest,
  runSpecTask,
  writeTaskResult,
} from './commands/runSpecTask';

export function activate(context: vscode.ExtensionContext) {
  const workspaceFolder = vscode.workspace.workspaceFolders?.[0];

  const disposable = vscode.commands.registerCommand('specpilot.runSpecTask', async (payload) => {
    await runSpecTask(payload);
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

      const result = await runSpecTask(request);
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
    new vscode.RelativePattern(workspaceFolder, '.specpilot/pending-task.json'),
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
