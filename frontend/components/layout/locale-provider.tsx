"use client";

import {
  createContext,
  ReactNode,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";

export type Locale = "zh" | "en";

type MessageKey = keyof typeof messages.zh;
type Messages = Record<MessageKey, string>;

type LocaleContextValue = {
  locale: Locale;
  setLocale: (locale: Locale) => void;
  t: Messages;
};

const LOCALE_STORAGE_KEY = "linknote-locale";

const messages = {
  zh: {
    navTagline: "下载视频到本地",
    workspace: "工作台",
    localMode: "本地模式",
    videoLinkImport: "🔗 视频链接",
    videoLinkImportDesc: "粘贴任意 yt-dlp 支持的视频链接，例如 Bilibili、YouTube、Twitter、X、TikTok、抖音、微博等。",
    processVideoLink: "下载视频",
    videoLinkPlaceholder: "粘贴视频链接，例如 https://www.bilibili.com/video/BVxxxx",
    enterUrl: "请输入视频链接",
    curlImport: "📋 粘贴 curl",
    curlImportDesc: "从浏览器 DevTools「Copy as cURL」复制的任意请求，系统会原样重放并保存响应内容。",
    processCurlImport: "下载",
    curlPlaceholder: "粘贴完整的 curl 命令（含 URL、headers、cookies）",
    enterCurl: "请粘贴完整的 curl 命令",
    curlHint: "若响应是 m3u8（HLS 播放列表），系统会自动下载所有分片并用 ffmpeg 合成 mp4。",
    processing: "处理中...",
    downloadSuccess: "下载完成",
    downloadFailed: "下载失败",
    openDownloadsFolder: "打开下载目录",
    savedTo: "已保存到",
    size: "大小",
  },
  en: {
    navTagline: "Download videos locally",
    workspace: "Workspace",
    localMode: "Local Mode",
    videoLinkImport: "🔗 Video URL",
    videoLinkImportDesc: "Paste any yt-dlp-supported URL — Bilibili, YouTube, Twitter/X, TikTok, Douyin, Weibo, etc.",
    processVideoLink: "Download",
    videoLinkPlaceholder: "Paste a video URL, e.g. https://www.bilibili.com/video/BVxxxx",
    enterUrl: "Please paste a video URL",
    curlImport: "📋 Paste curl",
    curlImportDesc: "Paste any request copied from browser DevTools \"Copy as cURL\". The system replays it verbatim and saves the response.",
    processCurlImport: "Download",
    curlPlaceholder: "Paste the full curl command (URL, headers, cookies)",
    enterCurl: "Please paste a curl command",
    curlHint: "If the response is an m3u8 (HLS playlist), all segments are downloaded and muxed into mp4 via ffmpeg.",
    processing: "Processing...",
    downloadSuccess: "Download finished",
    downloadFailed: "Download failed",
    openDownloadsFolder: "Open downloads folder",
    savedTo: "Saved to",
    size: "Size",
  },
} as const;

const LocaleContext = createContext<LocaleContextValue | null>(null);

export function LocaleProvider({ children }: { children: ReactNode }) {
  const [locale, setLocale] = useState<Locale>("zh");

  useEffect(() => {
    const saved = window.localStorage.getItem(LOCALE_STORAGE_KEY) as Locale | null;
    if (saved === "zh" || saved === "en") {
      setLocale(saved);
    }
  }, []);

  useEffect(() => {
    window.localStorage.setItem(LOCALE_STORAGE_KEY, locale);
  }, [locale]);

  const value = useMemo(
    () => ({
      locale,
      setLocale,
      t: messages[locale],
    }),
    [locale],
  );

  return <LocaleContext.Provider value={value}>{children}</LocaleContext.Provider>;
}

export function useLocale() {
  const context = useContext(LocaleContext);
  if (!context) {
    throw new Error("useLocale must be used inside LocaleProvider");
  }
  return context;
}
