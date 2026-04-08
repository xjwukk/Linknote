function resolveApiBase(): string {
  if (typeof window !== "undefined") {
    return "";
  }

  const serverApiBase = process.env.NEXT_SERVER_API_BASE?.trim();
  if (serverApiBase) {
    return serverApiBase.replace(/\/$/, "");
  }

  const appUrl = process.env.NEXT_PUBLIC_APP_URL?.trim();
  if (appUrl) {
    return appUrl.replace(/\/$/, "");
  }

  return "http://127.0.0.1:3000";
}

export const API_BASE = resolveApiBase();

