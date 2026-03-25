import { notFound } from "next/navigation";

import { DeleteTaskButton } from "@/components/task/delete-task-button";
import { TaskAutoRefresh } from "@/components/task/task-auto-refresh";
import { TaskFilesPanel } from "@/components/task/task-files-panel";
import { TaskOverview } from "@/components/task/task-overview";
import { TaskStatusPanel } from "@/components/task/task-status-panel";
import { fetchTask } from "@/lib/api";

export default async function TaskDetailPage({
  params,
}: {
  params: Promise<{ taskId: string }>;
}) {
  const { taskId } = await params;
  const task = await fetchTask(taskId);

  if (!task) {
    notFound();
  }

  return (
    <div className="task-layout">
      <TaskAutoRefresh active={task.status === "processing" || task.status === "pending"} />
      <TaskStatusPanel task={task} />
      <div className="page-stack">
        <TaskOverview task={task} />
      </div>
      <div className="task-side-stack">
        <TaskFilesPanel files={task.files} />
        <section className="panel side-bottom-actions">
          <DeleteTaskButton taskId={task.task_id} redirectToHistory />
        </section>
      </div>
    </div>
  );
}
