import { useEffect, useState } from 'react';
import type { ArtifactView, TaskDiagnosticsView } from '../../lib/types';

type ArtifactPreviewProps = {
  artifacts: ArtifactView[];
  diagnostics: TaskDiagnosticsView | null;
};

export function ArtifactPreview({ artifacts, diagnostics }: ArtifactPreviewProps) {
  const [selectedId, setSelectedId] = useState<string>(artifacts[0]?.id ?? '');

  useEffect(() => {
    if (artifacts.length === 0) {
      setSelectedId('');
      return;
    }

    const hasSelection = artifacts.some((artifact) => artifact.id === selectedId);
    if (!hasSelection) {
      setSelectedId(artifacts[0].id);
    }
  }, [artifacts, selectedId]);

  const selectedArtifact = artifacts.find((artifact) => artifact.id === selectedId) ?? artifacts[0];

  return (
    <section className="panel">
      <h2>Spec Artifact Preview</h2>
      <p>The web UI is currently reading artifact metadata from the backend task endpoints.</p>

      {diagnostics ? (
        <div className="diagnostics-card">
          <div className="diagnostics-grid">
            <div>
              <span className="diagnostics-label">Extension</span>
              <strong>{diagnostics.extensionVersion}</strong>
            </div>
            <div>
              <span className="diagnostics-label">Generated</span>
              <strong>{diagnostics.generatedAt}</strong>
            </div>
            <div>
              <span className="diagnostics-label">Generator</span>
              <strong>{diagnostics.generatorMode}</strong>
            </div>
            <div>
              <span className="diagnostics-label">LLM Status</span>
              <strong>{diagnostics.llmStatus}</strong>
            </div>
          </div>

          {diagnostics.generatorMode === 'llm' ? (
            <div className="diagnostics-section">
              <span className="diagnostics-label">LLM Model</span>
              <div className="chip-row">
                <span className="detail-chip">{diagnostics.llmModel}</span>
                <span className="detail-chip">temp={diagnostics.llmTemperature}</span>
                <span className="detail-chip">max_tokens={diagnostics.llmMaxTokens}</span>
                {diagnostics.llmErrorMessage ? <span className="detail-chip muted">{diagnostics.llmErrorMessage}</span> : null}
              </div>
            </div>
          ) : null}

          <div className="diagnostics-section">
            <span className="diagnostics-label">Legacy Desktop Projects</span>
            <div className="chip-row">
              {diagnostics.legacyDesktopProjects.length > 0 ? diagnostics.legacyDesktopProjects.map((projectPath) => (
                <span key={projectPath} className="detail-chip">{projectPath}</span>
              )) : <span className="detail-chip muted">None detected</span>}
            </div>
          </div>

          <div className="diagnostics-section">
            <span className="diagnostics-label">Config Types</span>
            <div className="chip-row">
              {diagnostics.configKinds.length > 0 ? diagnostics.configKinds.map((configKind) => (
                <span key={configKind} className="detail-chip">{configKind}</span>
              )) : <span className="detail-chip muted">None detected</span>}
            </div>
          </div>

          <div className="diagnostics-section">
            <span className="diagnostics-label">Config Files</span>
            <ul className="diagnostics-list">
              {diagnostics.configFiles.length > 0 ? diagnostics.configFiles.map((configFile) => (
                <li key={configFile}>{configFile}</li>
              )) : <li>No config files detected.</li>}
            </ul>
          </div>
        </div>
      ) : null}

      <div className="artifact-tabs">
        {artifacts.map((artifact) => (
          <button
            key={artifact.id}
            className={artifact.id === selectedArtifact?.id ? 'active' : ''}
            onClick={() => setSelectedId(artifact.id)}
            type="button"
          >
            {artifact.kind}
          </button>
        ))}
      </div>

      {selectedArtifact ? (
        <div className="artifact-view">
          <p className="artifact-path">{selectedArtifact.path}</p>
          <pre>{selectedArtifact.content}</pre>
        </div>
      ) : (
        <div className="artifact-view">Select a backend task to view its generated artifact entries.</div>
      )}
    </section>
  );
}
