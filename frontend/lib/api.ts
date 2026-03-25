import { API_BASE } from "./constants";
import type { AppSettings, ModelState, TaskDetail, TaskListItem } from "./types";

export async function fetchTasks(): Promise<TaskListItem[]> {
  try {
    const response = await fetch(`${API_BASE}/api/tasks`, { cache: "no-store" });
    if (!response.ok) {
      return [];
    }
    const data = await response.json();
    return data.items ?? [];
  } catch {
    return [];
  }
}

export async function fetchTask(taskId: string): Promise<TaskDetail | null> {
  try {
    const response = await fetch(`${API_BASE}/api/tasks/${taskId}`, {
      cache: "no-store",
    });
    if (!response.ok) {
      return null;
    }
    return response.json();
  } catch {
    return null;
  }
}

export async function fetchSettings(): Promise<AppSettings | null> {
  try {
    const response = await fetch(`${API_BASE}/api/settings`, { cache: "no-store" });
    if (!response.ok) {
      return null;
    }
    return response.json();
  } catch {
    return null;
  }
}

export async function saveSettings(settings: AppSettings): Promise<AppSettings> {
  const response = await fetch(`${API_BASE}/api/settings`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(settings),
  });
  if (!response.ok) {
    throw new Error("Failed to save settings");
  }
  return response.json();
}

export async function testNoteLLMSettings(
  settings: AppSettings,
): Promise<{ ok: boolean; message: string }> {
  const response = await fetch(`${API_BASE}/api/settings/test-note-llm`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(settings),
  });
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new Error(data?.detail ?? "Failed to test AI note settings");
  }
  return response.json();
}

export async function testAsrSettings(
  settings: AppSettings,
): Promise<{ ok: boolean; message: string }> {
  const response = await fetch(`${API_BASE}/api/settings/test-asr`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(settings),
  });
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new Error(data?.detail ?? "Failed to test ASR settings");
  }
  return response.json();
}

export async function deleteTask(taskId: string): Promise<void> {
  const response = await fetch(`${API_BASE}/api/tasks/${taskId}`, {
    method: "DELETE",
  });
  if (!response.ok) {
    throw new Error("Failed to delete task");
  }
}

export async function deleteTasks(taskIds: string[]): Promise<void> {
  const response = await fetch(`${API_BASE}/api/tasks/batch-delete`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ task_ids: taskIds }),
  });
  if (!response.ok) {
    throw new Error("Failed to delete tasks");
  }
}

export async function fetchModels(): Promise<ModelState[]> {
  const response = await fetch(`${API_BASE}/api/models`, { cache: "no-store" });
  if (!response.ok) {
    throw new Error("Failed to fetch models");
  }
  const data = await response.json();
  return data.items ?? [];
}

export async function downloadModel(modelKey: ModelState["key"]): Promise<ModelState> {
  const response = await fetch(`${API_BASE}/api/models/download`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ model_key: modelKey }),
  });
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new Error(data?.detail ?? "Failed to download model");
  }
  return response.json();
}

export async function deleteModel(modelKey: ModelState["key"]): Promise<ModelState> {
  const response = await fetch(`${API_BASE}/api/models/delete`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ model_key: modelKey }),
  });
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new Error(data?.detail ?? "Failed to delete model");
  }
  return response.json();
}
