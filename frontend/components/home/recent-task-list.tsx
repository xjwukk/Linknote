"use client";

import Link from "next/link";

import {
  translateStatus,
  useLocale,
} from "@/components/layout/locale-provider";
import { formatDate } from "@/lib/format";
import type { TaskListItem } from "@/lib/types";

export function RecentTaskList({ tasks }: { tasks: TaskListItem[] }) {
  const { locale, t } = useLocale();

  return (
    <section className="panel">
      <div className="panel-header">
        <h3>{t.recentTasks}</h3>
        <Link href="/history">{t.viewAll}</Link>
      </div>
      <div className="task-list">
        {tasks.length === 0 ? (
          <p className="empty-state">{t.noTasks}</p>
        ) : (
          tasks.slice(0, 6).map((task) => (
            <Link key={task.task_id} href={`/tasks/${task.task_id}`} className="task-card">
              <div className="task-meta">
                <span className="badge">{task.platform}</span>
                <span className="badge muted">{task.content_type}</span>
              </div>
              <h4>{task.title}</h4>
              <p>{formatDate(task.created_at)}</p>
              <strong className={`status ${task.status}`}>
                {translateStatus(task.status, locale)}
              </strong>
            </Link>
          ))
        )}
      </div>
    </section>
  );
}
