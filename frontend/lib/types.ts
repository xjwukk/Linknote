export type TaskStep = {
  name: string;
  status: string;
  message: string;
};

export type TaskFiles = {
  video?: string | null;
  article_html?: string | null;
  text_file?: string | null;
  segments_json?: string | null;
  summary_json?: string | null;
  original_markdown?: string | null;
  note_markdown?: string | null;
};

export type TaskListItem = {
  task_id: string;
  title: string;
  platform: string;
  content_type: string;
  status: string;
  created_at: string;
};

export type TaskDetail = {
  task_id: string;
  source_url: string;
  platform: string;
  content_type: string;
  title: string;
  author: string;
  published_at: string;
  created_at: string;
  status: string;
  steps: TaskStep[];
  files: TaskFiles;
  summary: string;
  highlights: string[];
  note_sections: { title: string; content: string }[];
  transcript_preview: string;
  note_generation_mode: "configured_llm" | "local_fallback";
  note_generation_message: string;
  note_generation_warning: boolean;
  asr_status: "not_applicable" | "succeeded" | "failed";
  asr_message: string;
  error_message: string;
};

export type AppSettings = {
  server_host: string;
  backend_port: number;
  frontend_port: number;
  output_directory: string;
  temp_directory: string;
  models_directory: string;
  ffmpeg_path: string;
  ytdlp_path: string;
  llm_provider: string;
  llm_api_base: string;
  llm_api_endpoint: string;
  llm_api_key: string;
  llm_model: string;
  note_prompt_template: string;
  asr_provider: string;
  asr_model_id: string;
  asr_model: string;
  asr_model_local_path: string;
  asr_language: string;
  asr_device: string;
  asr_compute_type: string;
};

export type ModelState = {
  key: "asr";
  title: string;
  description: string;
  repo_id: string;
  category: string;
  status: "ready" | "not_downloaded";
  local_path: string;
};
