import type { TaskView } from '../../lib/types';

type TaskListProps = {
  tasks: TaskView[];
  selectedTaskId: string;
  onSelectTask: (taskId: string) => void;
};

export function TaskList({ tasks, selectedTaskId, onSelectTask }: TaskListProps) {
  return (
    <section className="panel">
      <h2>Task Queue</h2>
      <p>These cards represent orchestration state from the backend and desktop agent.</p>

      {tasks.length === 0 ? (
        <div className="empty-state">No tasks yet. Submit a change request to create one.</div>
      ) : (
        <div className="task-list">
          {tasks.map((task) => (
            <article
              key={task.id}
              className={`task-card ${task.id === selectedTaskId ? 'active' : ''}`}
              onClick={() => onSelectTask(task.id)}
            >
              <div className="task-meta">
                <strong>{task.id}</strong>
                <span className="state-chip">{task.state}</span>
              </div>

              <h3>{task.title}</h3>
              <p>{task.projectName}</p>

              <div className="task-meta">
                <span>{task.branchName}</span>
                <span>{task.updatedAt}</span>
              </div>

              <div className="task-meta">
                <span>{task.artifactCount} artifacts</span>
                <span>Backend synced</span>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
