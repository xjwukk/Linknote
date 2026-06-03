export type DownloadResult = {
  filename: string;
  title: string;
  size: number;
  path: string;
  source: "url" | "curl";
  content_type?: string;
};
