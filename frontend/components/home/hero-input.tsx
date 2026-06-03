"use client";

import { ChangeEvent, KeyboardEvent, useState } from "react";

import { useLocale } from "@/components/layout/locale-provider";
import { downloadByCurl, downloadByUrl } from "@/lib/api";
import type { DownloadResult } from "@/lib/types";

type Mode = "" | "url" | "curl";

export function HeroInput() {
  const { t } = useLocale();
  const [videoUrl, setVideoUrl] = useState("");
  const [curlText, setCurlText] = useState("");
  const [loadingMode, setLoadingMode] = useState<Mode>("");
  const [error, setError] = useState("");
  const [result, setResult] = useState<DownloadResult | null>(null);

  function extractFirstUrl(input: string): string {
    const trimmed = input.trim();
    if (!trimmed) {
      return "";
    }
    const match = trimmed.match(/https?:\/\/[^\s　]+/i);
    if (!match?.[0]) {
      return "";
    }
    return match[0].replace(/[)\]}>,.!?]+$/g, "");
  }

  async function handleUrlSubmit() {
    setError("");
    setResult(null);
    setLoadingMode("url");
    try {
      const url = extractFirstUrl(videoUrl);
      if (!url) {
        throw new Error(t.enterUrl);
      }
      const data = await downloadByUrl(url);
      setResult(data);
      setVideoUrl("");
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : t.downloadFailed);
    } finally {
      setLoadingMode("");
    }
  }

  async function handleCurlSubmit() {
    setError("");
    setResult(null);
    setLoadingMode("curl");
    try {
      const normalized = curlText.trim();
      if (!normalized) {
        throw new Error(t.enterCurl);
      }
      const data = await downloadByCurl(normalized);
      setResult(data);
      setCurlText("");
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : t.downloadFailed);
    } finally {
      setLoadingMode("");
    }
  }

  function handleUrlKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === "Enter" && !loadingMode) {
      event.preventDefault();
      void handleUrlSubmit();
    }
  }

  function handleCurlKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey) && !loadingMode) {
      event.preventDefault();
      void handleCurlSubmit();
    }
  }

  function handleCurlFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) {
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      const text = typeof reader.result === "string" ? reader.result : "";
      setCurlText(text);
    };
    reader.readAsText(file);
    event.target.value = "";
  }

  return (
    <section className="hero-card">
      <div className="hero-copy">
        <span className="eyebrow">{t.workspace}</span>
        <h2>{t.navTagline}</h2>
      </div>
      <div className="intake-grid">
        <article className="intake-card">
          <div className="panel-header">
            <h3>{t.videoLinkImport}</h3>
          </div>
          <p className="muted-text intake-description">{t.videoLinkImportDesc}</p>
          <div className="intake-input-shell">
            <input
              className="hero-input"
              value={videoUrl}
              onChange={(event) => {
                setVideoUrl(event.target.value);
                setError("");
              }}
              onKeyDown={handleUrlKeyDown}
              placeholder={t.videoLinkPlaceholder}
              disabled={!!loadingMode}
            />
          </div>
          <div className="hero-actions hero-actions-stack">
            <div className="hero-button-row">
              <button
                className="primary-button"
                onClick={() => void handleUrlSubmit()}
                disabled={!!loadingMode}
              >
                {loadingMode === "url" ? t.processing : t.processVideoLink}
              </button>
            </div>
          </div>
        </article>

        <article className="intake-card">
          <div className="panel-header">
            <h3>{t.curlImport}</h3>
          </div>
          <p className="muted-text intake-description">{t.curlImportDesc}</p>
          <div className="intake-input-shell">
            <textarea
              className="hero-input"
              value={curlText}
              onChange={(event) => {
                setCurlText(event.target.value);
                setError("");
              }}
              onKeyDown={handleCurlKeyDown}
              placeholder={t.curlPlaceholder}
              disabled={!!loadingMode}
              rows={8}
            />
          </div>
          <div className="hero-actions hero-actions-stack">
            <div className="hero-button-row">
              <label className="secondary-button">
                <span>{t.curlImport} (file)</span>
                <input
                  type="file"
                  accept=".txt,.sh,text/*"
                  hidden
                  onChange={handleCurlFileChange}
                  disabled={!!loadingMode}
                />
              </label>
              <button
                className="primary-button"
                onClick={() => void handleCurlSubmit()}
                disabled={!!loadingMode}
              >
                {loadingMode === "curl" ? t.processing : t.processCurlImport}
              </button>
            </div>
            <div className="hero-action-meta">
              <div className="secondary-hint action-note">{t.curlHint}</div>
            </div>
          </div>
        </article>
      </div>

      <div className="hero-status-stack">
        {loadingMode ? <p className="status-hint">{t.processing}</p> : null}
        {error ? <p className="error-text">{error}</p> : null}
        {result && !error ? (
          <div className="result-card">
            <p className="result-title">✅ {t.downloadSuccess}</p>
            <dl className="result-meta">
              <div>
                <dt>{t.savedTo}</dt>
                <dd>
                  <code>{result.path}</code>
                </dd>
              </div>
              <div>
                <dt>{t.size}</dt>
                <dd>{formatBytes(result.size)}</dd>
              </div>
            </dl>
          </div>
        ) : null}
      </div>
    </section>
  );
}

function formatBytes(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes <= 0) {
    return "0 B";
  }
  const units = ["B", "KB", "MB", "GB", "TB"];
  let value = bytes;
  let unitIndex = 0;
  while (value >= 1024 && unitIndex < units.length - 1) {
    value /= 1024;
    unitIndex += 1;
  }
  return `${value.toFixed(value >= 100 || unitIndex === 0 ? 0 : 1)} ${units[unitIndex]}`;
}
