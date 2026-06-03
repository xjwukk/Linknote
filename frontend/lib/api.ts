import { API_BASE } from "./constants";
import type { DownloadResult } from "./types";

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

export async function downloadByUrl(url: string): Promise<DownloadResult> {
  try {
    const response = await fetch(buildApiUrl(`/api/download/url?url=${encodeURIComponent(url)}`), {
      method: "POST",
    });
    if (!response.ok) {
      return parseError(response, "URL 下载失败");
    }
    return response.json();
  } catch (error) {
    throw normalizeNetworkError(error, "URL 下载失败");
  }
}

export async function downloadByCurl(curl: string): Promise<DownloadResult> {
  try {
    const response = await fetch(buildApiUrl(`/api/download/curl`), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ curl }),
    });
    if (!response.ok) {
      return parseError(response, "curl 下载失败");
    }
    return response.json();
  } catch (error) {
    throw normalizeNetworkError(error, "curl 下载失败");
  }
}
