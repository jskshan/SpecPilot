import { useEffect, useState } from 'react';
import type { ArtifactView } from '../../lib/types';

type ArtifactPreviewProps = {
  artifacts: ArtifactView[];
};

export function ArtifactPreview({ artifacts }: ArtifactPreviewProps) {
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
