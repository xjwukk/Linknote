"use client";

import { useLocale } from "@/components/layout/locale-provider";
import { API_BASE } from "@/lib/constants";
import type { TaskFiles } from "@/lib/types";

const fileMeta: Record<string, { label: string; descriptionKey: FileDescriptionKey }> = {
  video: { label: "video.mp4", descriptionKey: "fileOriginalVideoDesc" },
  article_html: { label: "article.html", descriptionKey: "fileArticleHtmlDesc" },
  text_file: { label: "text file", descriptionKey: "fileTextDesc" },
  segments_json: { label: "segments.json", descriptionKey: "fileSegmentsDesc" },
  summary_json: { label: "summary.json", descriptionKey: "fileSummaryDesc" },
  original_markdown: { label: "original.md", descriptionKey: "fileOriginalMarkdownDesc" },
  note_markdown: { label: "note.md", descriptionKey: "fileNoteMarkdownDesc" },
};

type FileDescriptionKey =
  | "fileOriginalVideoDesc"
  | "fileArticleHtmlDesc"
  | "fileTextDesc"
  | "fileSegmentsDesc"
  | "fileSummaryDesc"
  | "fileOriginalMarkdownDesc"
  | "fileNoteMarkdownDesc";

export function TaskFilesPanel({ files }: { files: TaskFiles }) {
  const { t } = useLocale();
  const entries = Object.entries(files).filter(([, value]) => Boolean(value));

  return (
    <aside className="panel">
      <div className="panel-header">
        <h3>{t.files}</h3>
      </div>
      <div className="file-list">
        {entries.length === 0 ? (
          <p className="empty-state">{t.noFiles}</p>
        ) : (
          entries.map(([key, value]) => (
            <article key={key} className="file-item">
              <div className="file-copy">
                <strong>{fileMeta[key]?.label ?? key}</strong>
                <p className="muted-text">{t[fileMeta[key]?.descriptionKey ?? "fileTextDesc"]}</p>
              </div>
              <a className="file-link compact" href={`${API_BASE}${value}`}>
                {t.open}
              </a>
            </article>
          ))
        )}
      </div>
    </aside>
  );
}
