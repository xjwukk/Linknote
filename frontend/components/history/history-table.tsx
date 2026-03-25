"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import {
  translateStatus,
  useLocale,
} from "@/components/layout/locale-provider";
import { HistoryAutoRefresh } from "@/components/history/history-auto-refresh";
import { DeleteTaskButton } from "@/components/task/delete-task-button";
import { deleteTasks } from "@/lib/api";
import { formatDate } from "@/lib/format";
import type { TaskListItem } from "@/lib/types";

export function HistoryTable({ tasks }: { tasks: TaskListItem[] }) {
  const { locale, t } = useLocale();
  const router = useRouter();
  const [selectedTaskIds, setSelectedTaskIds] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const hasActiveTasks = tasks.some(
    (task) => task.status === "processing" || task.status === "pending",
  );
  const taskIds = useMemo(() => tasks.map((task) => task.task_id), [tasks]);
  const allSelected = taskIds.length > 0 && selectedTaskIds.length === taskIds.length;
  const partiallySelected = selectedTaskIds.length > 0 && !allSelected;
  const selectAllRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    setSelectedTaskIds((current) => current.filter((taskId) => taskIds.includes(taskId)));
  }, [taskIds]);

  useEffect(() => {
    if (selectAllRef.current) {
      selectAllRef.current.indeterminate = partiallySelected;
    }
  }, [partiallySelected]);

  function toggleTask(taskId: string) {
    setSelectedTaskIds((current) =>
      current.includes(taskId)
        ? current.filter((item) => item !== taskId)
        : [...current, taskId],
    );
  }

  function toggleAll() {
    setSelectedTaskIds(allSelected ? [] : taskIds);
  }

  async function handleBatchDelete() {
    if (selectedTaskIds.length === 0) {
      return;
    }
    const confirmed = window.confirm(t.deleteSelectedConfirm);
    if (!confirmed) {
      return;
    }

    setLoading(true);
    setError("");
    try {
      await deleteTasks(selectedTaskIds);
      setSelectedTaskIds([]);
      router.refresh();
    } catch {
      setError(t.deleteFailed);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="panel">
      <HistoryAutoRefresh active={hasActiveTasks} />
        {hasActiveTasks ? <p className="status-hint">{t.historyRefreshing}</p> : null}
      <div className="history-toolbar history-toolbar-card">
        <div className="history-toolbar-copy">
          <label className="history-select-all">
            <input ref={selectAllRef} type="checkbox" checked={allSelected} onChange={toggleAll} />
            <span>{t.selectAll}</span>
          </label>
          <span className="history-selection-badge">
            {t.selectedCount.replace("{{count}}", String(selectedTaskIds.length))}
          </span>
        </div>
        <div className="history-toolbar-actions">
          {selectedTaskIds.length > 0 ? (
            <button className="ghost-button slim-button" type="button" onClick={() => setSelectedTaskIds([])}>
              {t.clearSelection}
            </button>
          ) : null}
          <button
            className="danger-button slim-button"
            type="button"
            onClick={handleBatchDelete}
            disabled={selectedTaskIds.length === 0 || loading}
          >
            {loading ? t.deleting : t.deleteSelected}
          </button>
        </div>
      </div>
      {error ? <p className="inline-error">{error}</p> : null}
      <div className="history-table">
        <div className="history-head">
          <span />
          <span>{t.task}</span>
          <span>{t.platform}</span>
          <span>{t.type}</span>
          <span>{t.status}</span>
          <span>{t.created}</span>
          <span>{t.actions}</span>
        </div>
        {tasks.map((task) => (
          <div
            key={task.task_id}
            className={`history-row ${selectedTaskIds.includes(task.task_id) ? "selected" : ""}`}
          >
            <label className="history-checkbox">
              <input
                type="checkbox"
                checked={selectedTaskIds.includes(task.task_id)}
                onChange={() => toggleTask(task.task_id)}
              />
            </label>
            <span>{task.title}</span>
            <span>{task.platform}</span>
            <span>{task.content_type}</span>
            <span>{translateStatus(task.status, locale)}</span>
            <span>{formatDate(task.created_at)}</span>
            <div className="row-actions row-actions-compact">
              <Link className="history-open-link" href={`/tasks/${task.task_id}`}>
                {t.open}
              </Link>
              <DeleteTaskButton
                taskId={task.task_id}
                compact
                onDeleted={() => {
                  setSelectedTaskIds((current) => current.filter((item) => item !== task.task_id));
                  setError("");
                }}
              />
            </div>
          </div>
        ))}
      </div>
    </section>
  );
}
