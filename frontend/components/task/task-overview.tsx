"use client";

import { useLocale } from "@/components/layout/locale-provider";
import type { TaskDetail } from "@/lib/types";

export function TaskOverview({ task }: { task: TaskDetail }) {
  const { t } = useLocale();
  const isActive = task.status === "processing" || task.status === "pending";
  const visibleSections = task.note_sections.slice(0, 5);
  const overviewHighlights = task.highlights.slice(0, 3);

  return (
    <div className="task-content-grid">
      <section className="panel">
        <div className="panel-header">
          <h3>{t.overview}</h3>
        </div>
        {isActive ? <p className="status-hint">{t.autoRefreshing}</p> : null}
        <div className={`note-source-banner ${task.note_generation_warning ? "warning" : "success"}`}>
          <strong>
            {task.note_generation_warning ? t.fallbackNoticeTitle : t.noteGeneratedByLlm}
          </strong>
          <p>{task.note_generation_message || (task.note_generation_warning ? t.fallbackNoticeBody : t.noteGeneratedByLlm)}</p>
        </div>
        <p className="lead-text">{task.summary || t.summaryUnavailable}</p>
        <div className="bullet-list">
          {overviewHighlights.length === 0 ? (
            <p className="empty-state">{t.noHighlights}</p>
          ) : (
            overviewHighlights.map((highlight) => <p key={highlight}>• {highlight}</p>)
          )}
        </div>
      </section>
      <section className="panel">
        <div className="panel-header">
          <h3>{t.noteSections}</h3>
        </div>
        <div className="section-stack">
          {visibleSections.length === 0 ? (
            <p className="empty-state">{t.noNote}</p>
          ) : (
            visibleSections.map((section) => (
              <article key={section.title} className="note-section-card">
                <h4>{section.title}</h4>
                <div className="section-content">
                  {section.content.split("\n").map((line) => (
                    <p key={`${section.title}-${line}`}>{line}</p>
                  ))}
                </div>
              </article>
            ))
          )}
        </div>
      </section>
    </div>
  );
}
