import { mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import * as path from 'node:path';
import * as vscode from 'vscode';

export type SpecTaskPayload = {
  taskId: string;
  title: string;
  request: string;
  targetBranch?: string;
};

type SpecGeneratorMode = 'template' | 'llm';

export type SpecArtifactResult = {
  kind: string;
  filePath: string;
};

export type SpecTaskResult = {
  taskId: string;
  outputDirectory: string;
  artifacts: SpecArtifactResult[];
  generatedAt: string;
  extensionVersion: string;
  generatorMode: SpecGeneratorMode;
  workspacePath: string;
  scanData: WorkspaceScanSummary;
  scanSummary: {
    solutionCount: number;
    projectCount: number;
    testProjectCount: number;
    configFileCount: number;
    namespaceSampleCount: number;
    legacyDesktopProjectCount: number;
    primaryProjectPaths: string[];
    legacyDesktopProjectPaths: string[];
    solutionPaths: string[];
    configFiles: string[];
    configKinds: string[];
    projectTypes: string[];
  };
};

const artifactDefinitions = [
  { kind: 'change-request', filename: '01-change-request.md' },
  { kind: 'impact-analysis', filename: '02-impact-analysis.md' },
  { kind: 'change-spec', filename: '03-change-spec.md' },
  { kind: 'validation-checklist', filename: '04-validation-checklist.md' },
  { kind: 'gitlab-delivery', filename: '05-gitlab-delivery.md' },
] as const;

function getSpecGeneratorMode(): SpecGeneratorMode {
  return process.env.SPEC_PILOT_SPEC_GENERATOR_MODE?.trim().toLowerCase() === 'llm' ? 'llm' : 'template';
}

function getBridgeNamespace() {
  const namespaceValue = process.env.SPEC_PILOT_BRIDGE_NAMESPACE?.trim();
  return namespaceValue ? namespaceValue : null;
}

type ProjectSummary = {
  path: string;
  name: string;
  assemblyName: string | null;
  rootNamespace: string | null;
  outputType: string | null;
  targetFrameworkVersion: string | null;
  targetFrameworkProfile: string | null;
  packageReferences: string[];
  projectReferences: string[];
  isTestProject: boolean;
  usesWindowsForms: boolean;
  usesLegacyPackagesConfig: boolean;
  projectStyle: 'legacy-winforms-desktop' | 'desktop' | 'library-or-service';
};

type WorkspaceScanSummary = {
  workspacePath: string;
  solutionPaths: string[];
  projects: ProjectSummary[];
  testProjects: ProjectSummary[];
  configFiles: string[];
  namespaceSamples: string[];
  controllerFiles: string[];
  serviceFiles: string[];
  repositoryFiles: string[];
  dtoFiles: string[];
  entityFiles: string[];
  formFiles: string[];
  designerFiles: string[];
  packageReferences: string[];
  legacyPackageConfigFiles: string[];
  desktopConfigFiles: string[];
  projectTypes: string[];
};

function uniqueSorted(values: string[]) {
  return [...new Set(values)].sort((left, right) => left.localeCompare(right));
}

function limitList(values: string[], limit = 8) {
  return values.slice(0, limit);
}

function toRelativePath(workspacePath: string, filePath: string) {
  return path.relative(workspacePath, filePath).replace(/\\/g, '/');
}

function parseFirstMatch(source: string, regex: RegExp) {
  const match = source.match(regex);
  return match?.[1]?.trim() ?? null;
}

function parseAllMatches(source: string, regex: RegExp) {
  return [...source.matchAll(regex)]
    .map((match) => match[1]?.trim())
    .filter((value): value is string => Boolean(value));
}

function isTestProjectPath(projectPath: string, projectName: string, content: string) {
  if (/<IsTestProject>\s*true\s*<\/IsTestProject>/i.test(content)) {
    return true;
  }

  if (/(Microsoft\.NET\.Test\.Sdk|xunit|nunit|mstest)/i.test(content)) {
    return true;
  }

  const normalizedProjectName = projectName.toLowerCase();
  if (/^(tests?|unittests?|integrationtests?)$/i.test(normalizedProjectName)) {
    return true;
  }

  if (/[._-](tests?|unittests?|integrationtests?)$/i.test(normalizedProjectName)) {
    return true;
  }

  const pathSegments = projectPath
    .replace(/\\/g, '/')
    .split('/')
    .map((segment) => segment.toLowerCase());

  return pathSegments.some((segment) => /^(tests?|unit-?tests?|integration-?tests?)$/.test(segment));
}

async function scanProjectFile(workspacePath: string, projectUri: vscode.Uri): Promise<ProjectSummary> {
  const content = await readFile(projectUri.fsPath, 'utf8');
  const relativePath = toRelativePath(workspacePath, projectUri.fsPath);
  const packageReferences = uniqueSorted(
    parseAllMatches(content, /<PackageReference\s+Include="([^"]+)"/g),
  );
  const projectReferences = uniqueSorted(
    parseAllMatches(content, /<ProjectReference\s+Include="([^"]+)"/g),
  );
  const assemblyName = parseFirstMatch(content, /<AssemblyName>([^<]+)<\/AssemblyName>/);
  const rootNamespace = parseFirstMatch(content, /<RootNamespace>([^<]+)<\/RootNamespace>/);
  const outputType = parseFirstMatch(content, /<OutputType>([^<]+)<\/OutputType>/);
  const targetFrameworkVersion = parseFirstMatch(content, /<TargetFrameworkVersion>([^<]+)<\/TargetFrameworkVersion>/);
  const targetFrameworkProfile = parseFirstMatch(content, /<TargetFrameworkProfile>([^<]+)<\/TargetFrameworkProfile>/);
  const fileStem = path.basename(projectUri.fsPath, path.extname(projectUri.fsPath));
  const usesWindowsForms = /System\.Windows\.Forms/.test(content) || /<SubType>Form<\/SubType>/.test(content);
  const usesLegacyPackagesConfig = /packages\.config/i.test(content);
  const isDesktopOutput = /winexe|exe/i.test(outputType ?? '');
  const isTestProject = isTestProjectPath(relativePath, fileStem, content);
  const projectStyle = usesWindowsForms && isDesktopOutput
    ? 'legacy-winforms-desktop'
    : isDesktopOutput
      ? 'desktop'
      : 'library-or-service';

  return {
    path: relativePath,
    name: fileStem,
    assemblyName,
    rootNamespace,
    outputType,
    targetFrameworkVersion,
    targetFrameworkProfile,
    packageReferences,
    projectReferences,
    isTestProject,
    usesWindowsForms,
    usesLegacyPackagesConfig,
    projectStyle,
  };
}

async function extractNamespaceSamples(workspacePath: string) {
  const files = await vscode.workspace.findFiles(
    new vscode.RelativePattern(workspacePath, '**/*.cs'),
    '**/{bin,obj,.git,node_modules,specs}/**',
    40,
  );

  const namespaces = new Set<string>();
  const controllerFiles: string[] = [];
  const serviceFiles: string[] = [];
  const repositoryFiles: string[] = [];
  const dtoFiles: string[] = [];
  const entityFiles: string[] = [];
  const formFiles: string[] = [];
  const designerFiles: string[] = [];

  for (const file of files) {
    const relativePath = toRelativePath(workspacePath, file.fsPath);
    const lowerRelativePath = relativePath.toLowerCase();

    if (lowerRelativePath.includes('controller')) {
      controllerFiles.push(relativePath);
    }
    if (lowerRelativePath.includes('service')) {
      serviceFiles.push(relativePath);
    }
    if (lowerRelativePath.includes('repository')) {
      repositoryFiles.push(relativePath);
    }
    if (lowerRelativePath.includes('dto') || lowerRelativePath.includes('contract')) {
      dtoFiles.push(relativePath);
    }
    if (lowerRelativePath.includes('entity') || lowerRelativePath.includes('model')) {
      entityFiles.push(relativePath);
    }
    if (/form\d*\.cs$/.test(lowerRelativePath) || lowerRelativePath.endsWith('form.cs')) {
      formFiles.push(relativePath);
    }
    if (lowerRelativePath.endsWith('.designer.cs')) {
      designerFiles.push(relativePath);
    }

    try {
      const content = await readFile(file.fsPath, 'utf8');
      for (const namespaceValue of parseAllMatches(content, /namespace\s+([A-Za-z0-9_.]+)/g)) {
        namespaces.add(namespaceValue);
        if (namespaces.size >= 12) {
          break;
        }
      }
    } catch {
      // Ignore unreadable files and continue scanning the workspace.
    }

    if (namespaces.size >= 12) {
      continue;
    }
  }

  return {
    namespaceSamples: uniqueSorted([...namespaces]),
    controllerFiles: uniqueSorted(controllerFiles),
    serviceFiles: uniqueSorted(serviceFiles),
    repositoryFiles: uniqueSorted(repositoryFiles),
    dtoFiles: uniqueSorted(dtoFiles),
    entityFiles: uniqueSorted(entityFiles),
    formFiles: uniqueSorted(formFiles),
    designerFiles: uniqueSorted(designerFiles),
  };
}

async function scanWorkspace(workspacePath: string): Promise<WorkspaceScanSummary> {
  const [solutionUris, projectUris, configUris, codeShape] = await Promise.all([
    vscode.workspace.findFiles(
      new vscode.RelativePattern(workspacePath, '**/*.sln'),
      '**/{bin,obj,.git,node_modules,specs}/**',
      10,
    ),
    vscode.workspace.findFiles(
      new vscode.RelativePattern(workspacePath, '**/*.{csproj,fsproj}'),
      '**/{bin,obj,.git,node_modules,specs}/**',
      100,
    ),
    vscode.workspace.findFiles(
      new vscode.RelativePattern(workspacePath, '**/{appsettings*.json,*.config,*.settings,packages.config,Directory.Build.props,Directory.Packages.props}'),
      '**/{bin,obj,.git,node_modules,specs}/**',
      50,
    ),
    extractNamespaceSamples(workspacePath),
  ]);

  const projects = await Promise.all(projectUris.map((projectUri) => scanProjectFile(workspacePath, projectUri)));
  const testProjects = projects.filter((project) => project.isTestProject);
  const packageReferences = uniqueSorted(projects.flatMap((project) => project.packageReferences));
  const configFiles = uniqueSorted(configUris.map((uri) => toRelativePath(workspacePath, uri.fsPath)));
  const legacyPackageConfigFiles = configFiles.filter((filePath) => /(^|\/)packages\.config$/i.test(filePath));
  const desktopConfigFiles = configFiles.filter(
    (filePath) => /(^|\/)(app\.config|web\.config|.*\.settings)$/i.test(filePath),
  );
  const projectTypes = uniqueSorted(projects.map((project) => project.projectStyle));

  return {
    workspacePath,
    solutionPaths: uniqueSorted(solutionUris.map((uri) => toRelativePath(workspacePath, uri.fsPath))),
    projects: projects.sort((left, right) => left.path.localeCompare(right.path)),
    testProjects,
    configFiles,
    namespaceSamples: codeShape.namespaceSamples,
    controllerFiles: codeShape.controllerFiles,
    serviceFiles: codeShape.serviceFiles,
    repositoryFiles: codeShape.repositoryFiles,
    dtoFiles: codeShape.dtoFiles,
    entityFiles: codeShape.entityFiles,
    formFiles: codeShape.formFiles,
    designerFiles: codeShape.designerFiles,
    packageReferences,
    legacyPackageConfigFiles,
    desktopConfigFiles,
    projectTypes,
  };
}

function formatBulletList(values: string[], emptyMessage: string, limit = 8) {
  if (values.length === 0) {
    return `- ${emptyMessage}`;
  }

  return limitList(values, limit).map((value) => `- ${value}`).join('\n');
}

function formatNumberedList(values: string[], emptyMessage: string, limit = 8) {
  if (values.length === 0) {
    return `1. ${emptyMessage}`;
  }

  return limitList(values, limit)
    .map((value, index) => `${index + 1}. ${value}`)
    .join('\n');
}

function formatProjectSummary(project: ProjectSummary) {
  const details = [project.path];
  if (project.rootNamespace) {
    details.push(`namespace=${project.rootNamespace}`);
  }
  if (project.assemblyName) {
    details.push(`assembly=${project.assemblyName}`);
  }
  if (project.targetFrameworkVersion) {
    details.push(`framework=${project.targetFrameworkVersion}${project.targetFrameworkProfile ? ` (${project.targetFrameworkProfile})` : ''}`);
  }
  if (project.projectStyle === 'legacy-winforms-desktop') {
    details.push('style=legacy-winforms-desktop');
  }
  return details.join(' | ');
}

function detectConfigKind(filePath: string) {
  const normalizedPath = filePath.toLowerCase();
  if (normalizedPath.endsWith('appsettings.json') || normalizedPath.includes('/appsettings.')) {
    return 'appsettings-json';
  }
  if (normalizedPath.endsWith('/app.config')) {
    return 'app-config';
  }
  if (normalizedPath.endsWith('/web.config')) {
    return 'web-config';
  }
  if (normalizedPath.endsWith('.settings')) {
    return 'settings-settings';
  }
  if (normalizedPath.endsWith('/packages.config')) {
    return 'packages-config';
  }
  if (normalizedPath.endsWith('/directory.build.props')) {
    return 'directory-build-props';
  }
  if (normalizedPath.endsWith('/directory.packages.props')) {
    return 'directory-packages-props';
  }
  if (normalizedPath.endsWith('.config')) {
    return 'generic-config';
  }
  return 'other';
}

function createArtifactContent(
  taskId: string,
  title: string,
  request: string,
  targetBranch: string,
  scan: WorkspaceScanSummary,
) {
  const primaryProjects = scan.projects.filter((project) => !project.isTestProject);
  const desktopProjects = primaryProjects.filter((project) => project.projectStyle !== 'library-or-service');
  const legacyWinFormsProjects = primaryProjects.filter((project) => project.projectStyle === 'legacy-winforms-desktop');
  const referencedProjects = uniqueSorted(
    primaryProjects.flatMap((project) => project.projectReferences.map((reference) => reference.replace(/\\/g, '/'))),
  );

  return {
    '01-change-request.md': `# Change Request

## Document Metadata

- Task ID: ${taskId}
- Title: ${title}
- Target Branch: ${targetBranch}
- Workspace Path: ${scan.workspacePath}

## Original User Request

${request}

## Normalized Request Summary

${title}

## Known Repository Context

- Solutions discovered: ${scan.solutionPaths.length}
- Projects discovered: ${scan.projects.length}
- Test projects discovered: ${scan.testProjects.length}
- Configuration files discovered: ${scan.configFiles.length}
- Project styles detected: ${scan.projectTypes.join(', ') || 'none'}

## Initial Focus Areas

${formatBulletList(
  uniqueSorted([
    ...limitList(scan.solutionPaths, 2),
    ...limitList(primaryProjects.map((project) => project.path), 4),
    ...limitList(scan.configFiles, 3),
  ]),
  'Repository scan did not identify focus files yet.',
)}
`,
    '02-impact-analysis.md': `# Impact Analysis

## Scope Summary

The repository scan indicates that '${title}' should be assessed against the discovered C# solution and project boundaries before implementation begins.

## Affected C# Solution Areas

### Solution Files

${formatBulletList(scan.solutionPaths, 'No .sln files found in the workspace.', 4)}

### Primary Projects

${formatBulletList(primaryProjects.map(formatProjectSummary), 'No primary .csproj files found.', 8)}

### Desktop Project Classification

${formatBulletList(
  desktopProjects.map((project) => `${project.path} | output=${project.outputType ?? 'unknown'} | style=${project.projectStyle}`),
  'No desktop-style executable projects detected.',
  8,
)}

### Test Projects

${formatBulletList(scan.testProjects.map(formatProjectSummary), 'No test projects detected.', 6)}

### Namespace Samples

${formatBulletList(scan.namespaceSamples, 'No namespace declarations sampled yet.', 10)}

### Code Shape Indicators

- Controllers: ${scan.controllerFiles.length}
- Services: ${scan.serviceFiles.length}
- Repositories: ${scan.repositoryFiles.length}
- DTO or contract files: ${scan.dtoFiles.length}
- Entity or model files: ${scan.entityFiles.length}
- Forms: ${scan.formFiles.length}
- Designer files: ${scan.designerFiles.length}

### Desktop UI Hotspots

${formatBulletList(uniqueSorted([...scan.formFiles, ...scan.designerFiles]), 'No WinForms form or designer files detected.', 12)}

## Dependency Impact

### Package References

${formatBulletList(scan.packageReferences, 'No PackageReference entries found.', 12)}

### Legacy Package Management

${formatBulletList(scan.legacyPackageConfigFiles, 'No packages.config files found.', 12)}

### Project References

${formatBulletList(referencedProjects, 'No ProjectReference entries found.', 12)}

## API And Contract Impact

Potential API and contract changes should be checked against these controller and DTO hotspots:

${formatBulletList(uniqueSorted([...scan.controllerFiles, ...scan.dtoFiles]), 'No API-oriented files were detected by filename heuristics.', 12)}

## Data Impact

Potential data and persistence changes should be checked against these repository and entity hotspots:

${formatBulletList(uniqueSorted([...scan.repositoryFiles, ...scan.entityFiles]), 'No persistence-oriented files were detected by filename heuristics.', 12)}

## Configuration Impact

${formatBulletList(scan.configFiles, 'No appsettings, App.config, settings, or packages.config files were found.', 12)}

### Legacy Desktop Configuration Focus

${formatBulletList(scan.desktopConfigFiles, 'No legacy desktop config files such as App.config or Settings.settings were found.', 12)}

## Test Impact

${formatBulletList(scan.testProjects.map((project) => project.path), 'No dedicated test projects detected.', 8)}

## Risks

1. Filename heuristics may miss domain-specific folder names.
2. Solution-level dependencies should be manually confirmed before code changes.
3. Missing solution or test files may indicate a non-standard C# repository layout.
4. Legacy WinForms applications may rely on manual UI validation instead of dedicated test projects.

## Unknowns

1. Which controllers, services, or jobs are truly in scope for '${title}'.
2. Whether database schema changes are required.
3. Whether public contracts must remain backward compatible.
`,
    '03-change-spec.md': `# Change Spec

## Objective

Produce an implementation-ready specification for '${title}' using the current C# repository structure as context.

## Functional Requirements

1. Preserve the original request intent in the final implementation.
2. Identify the primary solution and project boundaries before editing code.
3. Capture any API, DTO, repository, configuration, and test impact in the implementation plan.
4. Support legacy desktop application structure when the repository is a WinForms-style executable project.

## Non-Functional Requirements

1. Keep the generated design aligned with the existing C# solution layout.
2. Avoid unnecessary cross-project coupling.
3. Preserve reviewability by keeping the change scoped to the identified modules.

## Proposed Design

Use the repository scan as the starting point for implementation planning. Prefer changes in these primary projects first:

${formatNumberedList(primaryProjects.map((project) => project.path), 'No primary projects found in the workspace.', 8)}

Legacy desktop projects detected for this request:

${formatBulletList(legacyWinFormsProjects.map(formatProjectSummary), 'No legacy WinForms desktop projects detected.', 8)}

## Affected Components

${formatBulletList(
  uniqueSorted([
    ...scan.controllerFiles,
    ...scan.serviceFiles,
    ...scan.repositoryFiles,
    ...scan.dtoFiles,
    ...scan.entityFiles,
    ...scan.formFiles,
    ...scan.designerFiles,
  ]),
  'No likely affected component files detected by filename heuristics.',
  16,
)}

## Interface Changes

Any interface changes should be reviewed against controller files, DTOs, and project references:

${formatBulletList(uniqueSorted([...scan.controllerFiles, ...scan.dtoFiles, ...referencedProjects]), 'No interface-related hints detected yet.', 12)}

## Data And Persistence Changes

${formatBulletList(uniqueSorted([...scan.repositoryFiles, ...scan.entityFiles]), 'No persistence-related hints detected yet.', 12)}

## Validation Rules

1. Confirm the target project and namespace before implementation.
2. Confirm whether controller contracts or DTOs need versioning.
3. Confirm whether any appsettings, App.config, Settings.settings, or packages.config changes need rollout.
4. For WinForms projects, confirm UI form behavior and designer-generated code remain consistent.

## Error Handling

1. Preserve current service and controller error boundaries where possible.
2. Ensure failures remain observable in logs and test coverage.

## Logging And Observability

1. Review existing logging points in the affected service and controller layers.
2. Add traceability for the new behavior if the request touches critical flows.
3. For legacy desktop projects, capture any user-visible UI state changes that need manual verification.

## Backward Compatibility

Check compatibility against:

${formatBulletList(uniqueSorted([...scan.controllerFiles, ...scan.dtoFiles, ...scan.configFiles]), 'No obvious backward compatibility hotspots detected.', 12)}

## Implementation Notes

- Target Branch: ${targetBranch}
- Workspace Path: ${scan.workspacePath}
- Solutions Found: ${scan.solutionPaths.length}
- Projects Found: ${scan.projects.length}

## Explicit Non-Goals

1. Do not infer unrelated module refactors without evidence from the request.
2. Do not change project structure unless the impacted project references require it.
3. Do not assume database migration work without validating persistence impact.
`,
    '04-validation-checklist.md': `# Validation Checklist

## Review Checklist

- The original request has been preserved.
- The normalized request is accurate.
- Solution files have been identified: ${scan.solutionPaths.length > 0 ? 'yes' : 'no'}.
- Project files have been identified: ${scan.projects.length > 0 ? 'yes' : 'no'}.
- Test project coverage has been identified: ${scan.testProjects.length > 0 ? 'yes' : 'no, manual desktop validation may be required'}.
- Configuration impact has been assessed using appsettings, App.config, Settings.settings, packages.config, or other discovered config files.
- Namespace and component samples have been included for reviewer context.
- Legacy desktop project style has been identified when applicable.

## Acceptance Checks

- The specification references concrete C# projects instead of generic placeholders.
- Controller, service, repository, DTO, and model hotspots are listed when present.
- Form, designer, and legacy desktop config hotspots are listed when present.
- The change remains implementation-ready and reviewable.
- The generated output does not assume unstated requirements.

## Implementation Readiness

- Ready for implementation if the affected project list matches the intended module.
- Needs clarification if the request spans more than one solution or domain boundary.
- Blocked by missing repository context if no .sln or .csproj files are present.
- Blocked by business decision if API or schema compatibility is unclear.
- Legacy WinForms projects may proceed with manual verification even when no automated test project is present.

## Reviewer Notes

- Solutions detected: ${scan.solutionPaths.length}
- Projects detected: ${scan.projects.length}
- Test projects detected: ${scan.testProjects.length}
- Package references sampled: ${Math.min(scan.packageReferences.length, 12)}
- Legacy desktop projects detected: ${legacyWinFormsProjects.length}
- Legacy desktop config files detected: ${scan.desktopConfigFiles.length}
`,
    '05-gitlab-delivery.md': `# GitLab Delivery

## Delivery Metadata

- Task ID: ${taskId}
- Source Branch: ${targetBranch}
- Delivery Status: Draft
- Workspace Path: ${scan.workspacePath}

## Artifact Summary

1. specs/changes/${taskId}/01-change-request.md
2. specs/changes/${taskId}/02-impact-analysis.md
3. specs/changes/${taskId}/03-change-spec.md
4. specs/changes/${taskId}/04-validation-checklist.md
5. specs/changes/${taskId}/05-gitlab-delivery.md

## Suggested Merge Request Title

docs(spec): add change package for ${taskId}

## Review Focus

1. Confirm the identified C# projects are truly in scope.
2. Confirm configuration and test impact are complete.
3. Confirm controller, DTO, repository, and entity hotspots match the requested change.
`,
  };
}

function getBridgeDirectory(workspacePath: string) {
  const namespaceValue = getBridgeNamespace();
  if (!namespaceValue) {
    return path.join(workspacePath, '.specpilot');
  }

  return path.join(workspacePath, '.specpilot', namespaceValue);
}

export function getPendingTaskRelativePath() {
  const namespaceValue = getBridgeNamespace();
  if (!namespaceValue) {
    return '.specpilot/pending-task.json';
  }

  return `.specpilot/${namespaceValue}/pending-task.json`;
}

function buildScanSummary(scan: WorkspaceScanSummary) {
  const primaryProjectPaths = scan.projects
    .filter((project) => !project.isTestProject)
    .map((project) => project.path);
  const legacyDesktopProjectCount = scan.projects.filter(
    (project) => project.projectStyle === 'legacy-winforms-desktop',
  ).length;
  const legacyDesktopProjectPaths = scan.projects
    .filter((project) => project.projectStyle === 'legacy-winforms-desktop')
    .map((project) => project.path);
  const configKinds = uniqueSorted(scan.configFiles.map((filePath) => detectConfigKind(filePath)));

  return {
    solutionCount: scan.solutionPaths.length,
    projectCount: scan.projects.length,
    testProjectCount: scan.testProjects.length,
    configFileCount: scan.configFiles.length,
    namespaceSampleCount: scan.namespaceSamples.length,
    legacyDesktopProjectCount,
    primaryProjectPaths: limitList(primaryProjectPaths, 12),
    legacyDesktopProjectPaths: limitList(legacyDesktopProjectPaths, 12),
    solutionPaths: limitList(scan.solutionPaths, 12),
    configFiles: limitList(scan.configFiles, 12),
    configKinds,
    projectTypes: scan.projectTypes,
  };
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

  const isAutomatedRun = Boolean(initialPayload);
  const generatorMode = getSpecGeneratorMode();

  const targetBranch = payload.targetBranch ?? `spec/${payload.taskId}`;
  const outputDirectory = path.join(workspaceFolder.uri.fsPath, 'specs', 'changes', payload.taskId);
  if (generatorMode === 'template') {
    await mkdir(outputDirectory, { recursive: true });
  }

  const scan = await scanWorkspace(workspaceFolder.uri.fsPath);

  const artifacts: Record<string, string> = generatorMode === 'template'
    ? createArtifactContent(
      payload.taskId,
      payload.title,
      payload.request,
      targetBranch,
      scan,
    )
    : {};
  if (generatorMode === 'template') {
    await Promise.all(
      Object.entries(artifacts).map(([filename, content]) =>
        writeFile(path.join(outputDirectory, filename), content, 'utf8'),
      ),
    );
  }

  const result: SpecTaskResult = {
    taskId: payload.taskId,
    outputDirectory,
    artifacts: generatorMode === 'template' ? artifactDefinitions.map((artifact) => ({
      kind: artifact.kind,
      filePath: path.join(outputDirectory, artifact.filename),
    })) : [],
    generatedAt: new Date().toISOString(),
    extensionVersion: 'unknown',
    generatorMode,
    workspacePath: workspaceFolder.uri.fsPath,
    scanData: scan,
    scanSummary: buildScanSummary(scan),
  };

  if (!isAutomatedRun) {
    void vscode.window.showInformationMessage(
      generatorMode === 'template'
        ? `Spec package created at ${outputDirectory}`
        : `Workspace scan completed. Desktop-agent LLM generation will write artifacts under ${outputDirectory}`,
    );
  }
  return result;
}
