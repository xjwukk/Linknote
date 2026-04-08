"use client";

import { ChangeEvent, KeyboardEvent, useState } from "react";
import { useRouter } from "next/navigation";

import { useLocale } from "@/components/layout/locale-provider";
import { createZsxqCurlTask } from "@/lib/api";
import { API_BASE } from "@/lib/constants";

export function HeroInput() {
  const { t } = useLocale();
  const [videoUrl, setVideoUrl] = useState("");
  const [articleUrl, setArticleUrl] = useState("");
  const [zsxqCurl, setZsxqCurl] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [loadingMode, setLoadingMode] = useState<"" | "video_url" | "article_url" | "upload" | "zsxq_curl">("");
  const [error, setError] = useState("");
  const router = useRouter();

  function extractFirstUrl(input: string): string {
    const trimmed = input.trim();
    if (!trimmed) {
      return "";
    }
    const directMatch = trimmed.match(/https?:\/\/[^\s\u3000]+/i);
    if (directMatch?.[0]) {
      return directMatch[0].replace(/[)\]}>,.!?]+$/g, "");
    }
    return "";
  }

  async function createUrlTask(url: string) {
    const response = await fetch(`${API_BASE}/api/tasks`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });
    if (!response.ok) {
      throw new Error(t.taskCreateFailed);
    }
    const data = await response.json();
    router.push(`/tasks/${data.task_id}`);
  }

  async function handleUploadSubmit() {
    setError("");
    setLoadingMode("upload");
    try {
      if (!file) {
        throw new Error(t.chooseVideo);
      }
      const formData = new FormData();
      formData.append("video", file);
      const response = await fetch(`${API_BASE}/api/tasks/upload`, {
        method: "POST",
        body: formData,
      });
      if (!response.ok) {
        throw new Error(t.taskCreateFailed);
      }
      const data = await response.json();
      router.push(`/tasks/${data.task_id}`);
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : t.taskCreateFailed);
    } finally {
      setLoadingMode("");
    }
  }

  async function handleZsxqCurlSubmit() {
    setError("");
    setLoadingMode("zsxq_curl");
    try {
      const normalizedCurl = zsxqCurl.trim();
      if (!normalizedCurl) {
        throw new Error(t.enterZsxqCurl);
      }
      const data = await createZsxqCurlTask(normalizedCurl);
      router.push(`/tasks/${data.task_id}`);
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : t.taskCreateFailed);
    } finally {
      setLoadingMode("");
    }
  }

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const nextFile = event.target.files?.[0] ?? null;
    setFile(nextFile);
    setError("");
  }

  async function handleVideoUrlSubmit() {
    setError("");
    setLoadingMode("video_url");
    try {
      const normalizedUrl = extractFirstUrl(videoUrl);
      if (!normalizedUrl) {
        throw new Error(t.enterUrl);
      }
      await createUrlTask(normalizedUrl);
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : t.taskCreateFailed);
    } finally {
      setLoadingMode("");
    }
  }

  async function handleArticleUrlSubmit() {
    setError("");
    setLoadingMode("article_url");
    try {
      const normalizedUrl = extractFirstUrl(articleUrl);
      if (!normalizedUrl) {
        throw new Error(t.enterUrl);
      }
      await createUrlTask(normalizedUrl);
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : t.taskCreateFailed);
    } finally {
      setLoadingMode("");
    }
  }

  function handleUrlKeyDown(
    event: KeyboardEvent<HTMLInputElement>,
    mode: "video_url" | "article_url",
  ) {
    if (event.key === "Enter" && !loadingMode) {
      event.preventDefault();
      void (mode === "video_url" ? handleVideoUrlSubmit() : handleArticleUrlSubmit());
    }
  }

  return (
    <section className="hero-card">
      <div className="hero-copy">
        <span className="eyebrow">{t.singleLinkWorkspace}</span>
        <h2>{t.heroTitle}</h2>
        <p>{t.heroDescription}</p>
      </div>
      <div className="intake-grid">
        <article className="intake-card">
          <div className="panel-header">
            <h3>{t.localVideoUpload}</h3>
          </div>
          <p className="muted-text intake-description">{t.localVideoUploadDesc}</p>
          <div className="intake-input-shell intake-upload-shell">
            <label className="upload-card">
              <span className="upload-title">{t.selectVideo}</span>
              <span className="upload-caption">{t.videoHint}</span>
              <input
                className="upload-input"
                type="file"
                accept="video/*,.mp4,.mov,.m4v,.webm,.mkv"
                onChange={handleFileChange}
                disabled={!!loadingMode}
              />
              <strong className="upload-file-name">
                {file ? `${t.selectedFile}: ${file.name}` : t.noFileSelected}
              </strong>
            </label>
          </div>
          <div className="hero-actions hero-actions-stack">
            <div className="hero-button-row">
              <button className="primary-button" onClick={() => void handleUploadSubmit()} disabled={!!loadingMode}>
                {loadingMode === "upload" ? t.processing : t.uploadVideo}
              </button>
            </div>
            <div className="hero-action-meta">
              <div className="secondary-hint action-note">{t.uploadHint}</div>
            </div>
          </div>
        </article>
        <article className="intake-card">
          <div className="panel-header">
            <h3>{t.zsxqCurlImport}</h3>
          </div>
          <p className="muted-text intake-description">{t.zsxqCurlImportDesc}</p>
          <div className="intake-input-shell">
            <textarea
              className="hero-input"
              value={zsxqCurl}
              onChange={(event) => {
                setZsxqCurl(event.target.value);
                setError("");
              }}
              placeholder={t.zsxqCurlPlaceholder}
              disabled={!!loadingMode}
              rows={8}
            />
          </div>
          <div className="hero-actions hero-actions-stack">
            <div className="hero-button-row">
              <button className="primary-button" onClick={() => void handleZsxqCurlSubmit()} disabled={!!loadingMode}>
                {loadingMode === "zsxq_curl" ? t.processing : t.processZsxqCurl}
              </button>
            </div>
            <div className="hero-action-meta">
              <div className="secondary-hint action-note">{t.zsxqCurlHint}</div>
            </div>
          </div>
        </article>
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
              onKeyDown={(event) => handleUrlKeyDown(event, "video_url")}
              placeholder={t.videoLinkPlaceholder}
              disabled={!!loadingMode}
            />
          </div>
          <div className="hero-actions hero-actions-stack">
            <div className="hero-button-row">
              <button className="primary-button" onClick={() => void handleVideoUrlSubmit()} disabled={!!loadingMode}>
                {loadingMode === "video_url" ? t.processing : t.processVideoLink}
              </button>
            </div>
            <div className="hero-action-meta">
              <div className="secondary-hint action-note action-placeholder" aria-hidden="true">
                {t.uploadHint}
              </div>
            </div>
          </div>
        </article>
        <article className="intake-card">
          <div className="panel-header">
            <h3>{t.articleLinkImport}</h3>
          </div>
          <p className="muted-text intake-description">{t.articleLinkImportDesc}</p>
          <div className="intake-input-shell">
            <input
              className="hero-input"
              value={articleUrl}
              onChange={(event) => {
                setArticleUrl(event.target.value);
                setError("");
              }}
              onKeyDown={(event) => handleUrlKeyDown(event, "article_url")}
              placeholder={t.articleLinkPlaceholder}
              disabled={!!loadingMode}
            />
          </div>
          <div className="hero-actions hero-actions-stack">
            <div className="hero-button-row">
              <button className="primary-button" onClick={() => void handleArticleUrlSubmit()} disabled={!!loadingMode}>
                {loadingMode === "article_url" ? t.processing : t.processArticleLink}
              </button>
            </div>
            <div className="hero-action-meta">
              <button
                className="secondary-button secondary-button-compact"
                onClick={() => setArticleUrl("https://example.com")}
                type="button"
                disabled={!!loadingMode}
              >
                {t.tryExample}
              </button>
            </div>
          </div>
        </article>
      </div>
      <div className="hero-status-stack">
        {loadingMode ? <p className="status-hint">{t.processing}</p> : null}
        {error ? <p className="error-text">{error}</p> : null}
      </div>
    </section>
  );
}
