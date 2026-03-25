"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import { useLocale } from "@/components/layout/locale-provider";
import { deleteTask } from "@/lib/api";

export function DeleteTaskButton({
  taskId,
  redirectToHistory = false,
  compact = false,
  onDeleted,
}: {
  taskId: string;
  redirectToHistory?: boolean;
  compact?: boolean;
  onDeleted?: () => void;
}) {
  const { t } = useLocale();
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleDelete() {
    const confirmed = window.confirm(t.deleteConfirm);
    if (!confirmed) {
      return;
    }
    setLoading(true);
    setError("");
    try {
      await deleteTask(taskId);
      onDeleted?.();
      if (redirectToHistory) {
        router.push("/history");
        router.refresh();
        return;
      }
      router.refresh();
    } catch {
      setError(t.deleteFailed);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="action-stack">
      <button
        className={compact ? "compact-danger-button" : "danger-button"}
        type="button"
        onClick={handleDelete}
        disabled={loading}
      >
        {loading ? t.deleting : t.deleteTask}
      </button>
      {!compact && error ? <p className="inline-error">{error}</p> : null}
    </div>
  );
}
