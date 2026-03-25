"use client";

import {
  translateAsrStatus,
  translateStatus,
  translateStep,
  useLocale,
} from "@/components/layout/locale-provider";
import { formatDate } from "@/lib/format";
import type { TaskDetail } from "@/lib/types";

export function TaskStatusPanel({ task }: { task: TaskDetail }) {
  const { locale, t } = useLocale();

  return (
    <aside className="side-card">
      <div className="side-section">
        <span className="eyebrow">{t.task}</span>
        <h2>{task.title}</h2>
        <p className="muted-text">{task.source_url}</p>
      </div>
      <div className="meta-list">
        <div><span>{t.platform}</span><strong>{task.platform}</strong></div>
        <div><span>{t.type}</span><strong>{task.content_type}</strong></div>
        <div><span>{t.status}</span><strong>{translateStatus(task.status, locale)}</strong></div>
        <div>
          <span>{t.aiNote}</span>
          <strong>{task.note_generation_warning ? t.noteGeneratedByFallback : t.noteGeneratedByLlm}</strong>
        </div>
        {task.content_type === "video" ? (
          <div>
            <span>{t.asrStatus}</span>
            <strong>{translateAsrStatus(task.asr_status, locale)}</strong>
          </div>
        ) : null}
        <div><span>{t.published}</span><strong>{task.published_at || t.unknown}</strong></div>
        <div><span>{t.created}</span><strong>{formatDate(task.created_at)}</strong></div>
      </div>
      {task.content_type === "video" && task.asr_message ? (
        <p className={task.asr_status === "failed" ? "error-text" : "muted-text"}>{task.asr_message}</p>
      ) : null}
      {task.note_generation_message ? (
        <p className={task.note_generation_warning ? "error-text" : "muted-text"}>{task.note_generation_message}</p>
      ) : null}
      <div className="step-list">
        {task.steps.map((step) => (
          <div key={step.name} className="step-item">
            <div>
              <strong>{translateStep(step.name, locale)}</strong>
              <p>{step.message || t.waiting}</p>
            </div>
            <span className={`status-dot ${step.status}`} />
          </div>
        ))}
      </div>
      {task.error_message ? <p className="error-text">{task.error_message}</p> : null}
    </aside>
  );
}
