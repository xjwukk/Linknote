import { API_BASE } from "./constants";
import type { AppSettings, ModelState, TaskDetail, TaskListItem } from "./types";

function buildApiUrl(path: string): string {
  return `${API_BASE}${path}`;
}

async function parseError(response: Response, fallback: string): Promise<never> {
  const data = await response.json().catch(() => null);
  throw new Error(data?.detail ?? fallback);
}

function normalizeNetworkError(error: unknown, fallback: string): Error {
  if (error instanceof Error) {
    if (error.name === "TypeError" && error.message === "Failed to fetch") {
      return new Error(`${fallback}：无法连接后端服务，请确认本地服务已启动。`);
    }
    return error;
  }
  return new Error(fallback);
}

export async function fetchTasks(): Promise<TaskListItem[]> {
  try {
    const response = await fetch(buildApiUrl(`/api/tasks`), { cache: "no-store" });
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
    const response = await fetch(buildApiUrl(`/api/tasks/${taskId}`), {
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
    const response = await fetch(buildApiUrl(`/api/settings`), { cache: "no-store" });
    if (!response.ok) {
      return null;
    }
    return response.json();
  } catch {
    return null;
  }
}

export async function saveSettings(settings: AppSettings): Promise<AppSettings> {
  try {
    const response = await fetch(buildApiUrl(`/api/settings`), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(settings),
    });
    if (!response.ok) {
      return parseError(response, "保存设置失败");
    }
    return response.json();
  } catch (error) {
    throw normalizeNetworkError(error, "保存设置失败");
  }
}

export async function testNoteLLMSettings(
  settings: AppSettings,
): Promise<{ ok: boolean; message: string }> {
  try {
    const response = await fetch(buildApiUrl(`/api/settings/test-note-llm`), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(settings),
    });
    if (!response.ok) {
      return parseError(response, "测试 AI 笔记设置失败");
    }
    return response.json();
  } catch (error) {
    throw normalizeNetworkError(error, "测试 AI 笔记设置失败");
  }
}

export async function testAsrSettings(
  settings: AppSettings,
): Promise<{ ok: boolean; message: string }> {
  try {
    const response = await fetch(buildApiUrl(`/api/settings/test-asr`), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(settings),
    });
    if (!response.ok) {
      return parseError(response, "测试 ASR 设置失败");
    }
    return response.json();
  } catch (error) {
    throw normalizeNetworkError(error, "测试 ASR 设置失败");
  }
}

export async function deleteTask(taskId: string): Promise<void> {
  try {
    const response = await fetch(buildApiUrl(`/api/tasks/${taskId}`), {
      method: "DELETE",
    });
    if (!response.ok) {
      return parseError(response, "删除任务失败");
    }
  } catch (error) {
    throw normalizeNetworkError(error, "删除任务失败");
  }
}

export async function deleteTasks(taskIds: string[]): Promise<void> {
  try {
    const response = await fetch(buildApiUrl(`/api/tasks/batch-delete`), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ task_ids: taskIds }),
    });
    if (!response.ok) {
      return parseError(response, "批量删除任务失败");
    }
  } catch (error) {
    throw normalizeNetworkError(error, "批量删除任务失败");
  }
}

export async function createZsxqCurlTask(curl: string): Promise<{ task_id: string; status: string }> {
  try {
    const response = await fetch(buildApiUrl(`/api/tasks/zsxq-curl`), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ curl }),
    });
    if (!response.ok) {
      return parseError(response, "创建知识星球任务失败");
    }
    return response.json();
  } catch (error) {
    throw normalizeNetworkError(error, "创建知识星球任务失败");
  }
}

export async function fetchModels(): Promise<ModelState[]> {
  try {
    const response = await fetch(buildApiUrl(`/api/models`), { cache: "no-store" });
    if (!response.ok) {
      return parseError(response, "获取模型列表失败");
    }
    const data = await response.json();
    return data.items ?? [];
  } catch (error) {
    throw normalizeNetworkError(error, "获取模型列表失败");
  }
}

export async function downloadModel(modelKey: ModelState["key"]): Promise<ModelState> {
  try {
    const response = await fetch(buildApiUrl(`/api/models/download`), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ model_key: modelKey }),
    });
    if (!response.ok) {
      return parseError(response, "下载模型失败");
    }
    return response.json();
  } catch (error) {
    throw normalizeNetworkError(error, "下载模型失败");
  }
}

export async function deleteModel(modelKey: ModelState["key"]): Promise<ModelState> {
  try {
    const response = await fetch(buildApiUrl(`/api/models/delete`), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ model_key: modelKey }),
    });
    if (!response.ok) {
      return parseError(response, "删除模型失败");
    }
    return response.json();
  } catch (error) {
    throw normalizeNetworkError(error, "删除模型失败");
  }
}
