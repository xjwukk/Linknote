"use client";

import { useEffect, useState } from "react";

import { useLocale } from "@/components/layout/locale-provider";
import {
  deleteModel,
  downloadModel,
  fetchModels,
  saveSettings,
  testAsrSettings,
  testNoteLLMSettings,
} from "@/lib/api";
import type { AppSettings, ModelState } from "@/lib/types";

type SettingsSectionKey = "server" | "paths" | "ai" | "asr";

const MODEL_OPTIONS = [
  "gpt-5-mini",
  "gpt-5.4",
  "gpt-5",
  "gpt-4.1-mini",
  "qwen-plus",
  "deepseek-chat",
  "claude-sonnet-4",
  "custom",
];

const ASR_MODEL_OPTIONS = [
  "SenseVoiceSmall",
  "tiny",
  "base",
  "small",
  "medium",
  "large-v3",
  "turbo",
];
const ASR_DEVICE_OPTIONS = ["cpu", "cuda", "auto"];
const ASR_COMPUTE_OPTIONS = ["int8", "int8_float16", "float16", "float32", "auto"];

export function SettingsForm({ settings }: { settings: AppSettings | null }) {
  const { t } = useLocale();
  const [form, setForm] = useState<AppSettings | null>(settings);
  const [modelChoice, setModelChoice] = useState("custom");
  const [models, setModels] = useState<ModelState[]>([]);
  const [modelActionKey, setModelActionKey] = useState("");
  const [savingSection, setSavingSection] = useState<SettingsSectionKey | "">("");
  const [testingAiNote, setTestingAiNote] = useState(false);
  const [testingAsr, setTestingAsr] = useState(false);
  const [sectionFeedback, setSectionFeedback] = useState<Record<SettingsSectionKey, string>>({
    server: "",
    paths: "",
    ai: "",
    asr: "",
  });
  const [aiFeedback, setAiFeedback] = useState("");
  const [asrFeedback, setAsrFeedback] = useState("");
  const [modelFeedback, setModelFeedback] = useState("");

  useEffect(() => {
    setForm(settings);
    if (!settings) {
      return;
    }
    setModelChoice(
      MODEL_OPTIONS.includes(settings.llm_model) ? settings.llm_model : "custom",
    );
  }, [settings]);

  useEffect(() => {
    let cancelled = false;
    async function loadModels() {
      try {
        const items = await fetchModels();
        if (!cancelled) {
          setModels(items);
        }
      } catch {
        if (!cancelled) {
          setModels([]);
        }
      }
    }
    void loadModels();
    return () => {
      cancelled = true;
    };
  }, []);

  if (!settings) {
    return <section className="panel"><p className="empty-state">{t.settingsUnavailable}</p></section>;
  }

  if (!form) {
    return null;
  }

  const isCustomModel = modelChoice === "custom";

  function updateField<K extends keyof AppSettings>(key: K, value: AppSettings[K]) {
    setForm((current) => (current ? { ...current, [key]: value } : current));
  }

  async function handleSave(section: SettingsSectionKey) {
    if (!form) {
      return;
    }
    setSavingSection(section);
    setSectionFeedback((current) => ({ ...current, [section]: "" }));
    try {
      const payload = {
        ...form,
        llm_model: isCustomModel ? form.llm_model : modelChoice,
      };
      const saved = await saveSettings(payload);
      setForm(saved);
      setSectionFeedback((current) => ({ ...current, [section]: t.saveSuccess }));
    } catch {
      setSectionFeedback((current) => ({ ...current, [section]: t.saveFailed }));
    } finally {
      setSavingSection("");
    }
  }

  async function handleTestAiNote() {
    if (!form) {
      return;
    }
    setTestingAiNote(true);
    setAiFeedback("");
    try {
      const payload = {
        ...form,
        llm_model: isCustomModel ? form.llm_model : modelChoice,
      };
      const result = await testNoteLLMSettings(payload);
      setAiFeedback(result.message);
    } catch (error) {
      setAiFeedback(error instanceof Error ? error.message : t.saveFailed);
    } finally {
      setTestingAiNote(false);
    }
  }

  async function handleTestAsr() {
    if (!form) {
      return;
    }
    setTestingAsr(true);
    setAsrFeedback("");
    try {
      const result = await testAsrSettings(form);
      setAsrFeedback(result.message);
    } catch (error) {
      setAsrFeedback(error instanceof Error ? error.message : t.saveFailed);
    } finally {
      setTestingAsr(false);
    }
  }

  async function refreshModels() {
    const items = await fetchModels();
    setModels(items);
  }

  async function handleModelDownload(modelKey: ModelState["key"]) {
    setModelActionKey(modelKey);
    setModelFeedback("");
    try {
      await downloadModel(modelKey);
      await refreshModels();
      setModelFeedback(t.saveSuccess);
    } catch (error) {
      setModelFeedback(error instanceof Error ? error.message : t.saveFailed);
    } finally {
      setModelActionKey("");
    }
  }

  async function handleModelDelete(modelKey: ModelState["key"]) {
    setModelActionKey(modelKey);
    setModelFeedback("");
    try {
      await deleteModel(modelKey);
      await refreshModels();
      setModelFeedback(t.saveSuccess);
    } catch (error) {
      setModelFeedback(error instanceof Error ? error.message : t.saveFailed);
    } finally {
      setModelActionKey("");
    }
  }

  const resolvedModel = isCustomModel ? form.llm_model : modelChoice;

  return (
    <section className="settings-flow">
      <div className="settings-main settings-main-single">
        <article className="panel settings-section-card">
          <div className="panel-header settings-section-header">
            <div>
              <span className="eyebrow">{t.localConfig}</span>
              <h3>{t.server}</h3>
            </div>
            <button
              className="primary-button slim-button"
              type="button"
              onClick={() => handleSave("server")}
              disabled={savingSection === "server"}
            >
              {savingSection === "server" ? t.saving : t.saveServerSettings}
            </button>
          </div>
          <div className="settings-subgrid settings-subgrid-tight">
            <label className="form-field">
              <span>{t.host}</span>
              <input value={form.server_host} onChange={(e) => updateField("server_host", e.target.value)} />
            </label>
            <label className="form-field">
              <span>{t.backendPort}</span>
              <input
                type="number"
                value={form.backend_port}
                onChange={(e) => updateField("backend_port", Number(e.target.value))}
              />
            </label>
            <label className="form-field">
              <span>{t.frontendPort}</span>
              <input
                type="number"
                value={form.frontend_port}
                onChange={(e) => updateField("frontend_port", Number(e.target.value))}
              />
            </label>
          </div>
          {sectionFeedback.server ? <p className="settings-feedback">{sectionFeedback.server}</p> : null}
        </article>

        <article className="panel settings-section-card">
          <div className="panel-header settings-section-header">
            <div>
              <span className="eyebrow">{t.localConfig}</span>
              <h3>{t.paths}</h3>
            </div>
            <button
              className="primary-button slim-button"
              type="button"
              onClick={() => handleSave("paths")}
              disabled={savingSection === "paths"}
            >
              {savingSection === "paths" ? t.saving : t.savePathSettings}
            </button>
          </div>
          <div className="settings-field-stack">
            <label className="form-field">
              <span>Output</span>
              <input value={form.output_directory} onChange={(e) => updateField("output_directory", e.target.value)} />
            </label>
            <label className="form-field">
              <span>Temp</span>
              <input value={form.temp_directory} onChange={(e) => updateField("temp_directory", e.target.value)} />
            </label>
            <label className="form-field">
              <span>{t.modelsDirectory}</span>
              <input value={form.models_directory} onChange={(e) => updateField("models_directory", e.target.value)} />
            </label>
            <div className="settings-subgrid settings-subgrid-tight">
              <label className="form-field">
                <span>ffmpeg</span>
                <input value={form.ffmpeg_path} onChange={(e) => updateField("ffmpeg_path", e.target.value)} />
              </label>
              <label className="form-field">
                <span>yt-dlp</span>
                <input value={form.ytdlp_path} onChange={(e) => updateField("ytdlp_path", e.target.value)} />
              </label>
            </div>
          </div>
          {sectionFeedback.paths ? <p className="settings-feedback">{sectionFeedback.paths}</p> : null}
        </article>

        <article className="panel settings-section-card">
          <div className="panel-header settings-section-header">
            <div>
              <span className="eyebrow">{t.ai}</span>
              <h3>{t.ai}</h3>
            </div>
            <button
              className="primary-button slim-button"
              type="button"
              onClick={() => handleSave("ai")}
              disabled={savingSection === "ai"}
            >
              {savingSection === "ai" ? t.saving : t.saveAiSettings}
            </button>
          </div>
          <div className="settings-section-stack">
            <section className="settings-subsection">
              <div className="settings-subsection-header">
                <h4>{t.provider}</h4>
              </div>
              <div className="settings-subgrid">
                <label className="form-field">
                  <span>{t.provider}</span>
                  <input value={form.llm_provider} onChange={(e) => updateField("llm_provider", e.target.value)} />
                </label>
                <label className="form-field settings-field-span-2">
                  <span>{t.providerUrl}</span>
                  <input value={form.llm_api_base} onChange={(e) => updateField("llm_api_base", e.target.value)} />
                </label>
                <label className="form-field settings-field-span-2">
                  <span>{t.apiKey}</span>
                  <input
                    type="password"
                    value={form.llm_api_key}
                    onChange={(e) => updateField("llm_api_key", e.target.value)}
                  />
                </label>
                <label className="form-field">
                  <span>{t.modelChoice}</span>
                  <select
                    value={modelChoice}
                    onChange={(e) => {
                      const next = e.target.value;
                      setModelChoice(next);
                      if (next !== "custom") {
                        updateField("llm_model", next);
                      }
                    }}
                  >
                    {MODEL_OPTIONS.map((option) => (
                      <option key={option} value={option}>
                        {option === "custom" ? t.customModel : option}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="form-field">
                  <span>{t.model}</span>
                  <input
                    value={form.llm_model}
                    disabled={!isCustomModel}
                    placeholder={t.customModelPlaceholder}
                    onChange={(e) => updateField("llm_model", e.target.value)}
                  />
                </label>
              </div>
            </section>

            <section className="settings-subsection">
              <div className="settings-subsection-header">
                <h4>{t.aiNote}</h4>
              </div>
              <div className="settings-field-stack">
                <div className="settings-inline-note">
                  <span className="badge">{resolvedModel || t.model}</span>
                  <p className="muted-text">{t.promptHint}</p>
                </div>
                <label className="form-field">
                  <span>{t.notePromptTemplate}</span>
                  <textarea
                    className="prompt-textarea"
                    value={form.note_prompt_template}
                    onChange={(e) => updateField("note_prompt_template", e.target.value)}
                  />
                </label>
                <div className="settings-inline-actions">
                  <small className="secondary-hint">{t.promptHint}</small>
                  <div className="settings-test-actions">
                    <button
                      className="secondary-button slim-button"
                      type="button"
                      onClick={() => updateField("note_prompt_template", settings.note_prompt_template)}
                    >
                      {t.restoreDefaultPrompt}
                    </button>
                    <button
                      className="secondary-button slim-button"
                      type="button"
                      onClick={handleTestAiNote}
                      disabled={testingAiNote || !!savingSection}
                    >
                      {testingAiNote ? t.testingAiNoteConfig : t.testAiNoteConfig}
                    </button>
                  </div>
                </div>
                {aiFeedback ? <p className="settings-feedback">{aiFeedback}</p> : null}
              </div>
            </section>
          </div>
          {sectionFeedback.ai ? <p className="settings-feedback">{sectionFeedback.ai}</p> : null}
        </article>

        <article className="panel settings-section-card">
          <div className="panel-header settings-section-header">
            <div>
              <span className="eyebrow">{t.asr}</span>
              <h3>{t.asr}</h3>
            </div>
            <button
              className="primary-button slim-button"
              type="button"
              onClick={() => handleSave("asr")}
              disabled={savingSection === "asr"}
            >
              {savingSection === "asr" ? t.saving : t.saveAsrSettings}
            </button>
          </div>
          <div className="settings-section-stack">
            <section className="settings-subsection">
              <div className="settings-subsection-header">
                <h4>{t.asrModel}</h4>
              </div>
              <div className="settings-subgrid settings-subgrid-tight">
                <label className="form-field">
                  <span>{t.asrProvider}</span>
                  <input value={form.asr_provider} onChange={(e) => updateField("asr_provider", e.target.value)} />
                </label>
                <label className="form-field">
                  <span>{t.asrModel}</span>
                  <select value={form.asr_model} onChange={(e) => updateField("asr_model", e.target.value)}>
                    {ASR_MODEL_OPTIONS.map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
            </section>

            <section className="settings-subsection">
              <div className="settings-subsection-header">
                <h4>{t.asrComputeType}</h4>
              </div>
              <div className="settings-field-stack">
                <div className="settings-subgrid settings-subgrid-tight">
                  <label className="form-field">
                    <span>{t.asrLanguage}</span>
                    <input value={form.asr_language} onChange={(e) => updateField("asr_language", e.target.value)} />
                  </label>
                  <label className="form-field">
                    <span>{t.asrDevice}</span>
                    <select value={form.asr_device} onChange={(e) => updateField("asr_device", e.target.value)}>
                      {ASR_DEVICE_OPTIONS.map((option) => (
                        <option key={option} value={option}>
                          {option}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="form-field">
                    <span>{t.asrComputeType}</span>
                    <select
                      value={form.asr_compute_type}
                      onChange={(e) => updateField("asr_compute_type", e.target.value)}
                    >
                      {ASR_COMPUTE_OPTIONS.map((option) => (
                        <option key={option} value={option}>
                          {option}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>
                <div className="settings-inline-actions">
                  <span className="muted-text">{form.asr_model_local_path || form.asr_model_id}</span>
                  <button
                    className="secondary-button slim-button"
                    type="button"
                    onClick={handleTestAsr}
                    disabled={testingAsr || !!savingSection}
                  >
                    {testingAsr ? t.testingAsrConfig : t.testAsrConfig}
                  </button>
                </div>
                {asrFeedback ? <p className="settings-feedback">{asrFeedback}</p> : null}
              </div>
            </section>
          </div>
          {sectionFeedback.asr ? <p className="settings-feedback">{sectionFeedback.asr}</p> : null}
        </article>

        <article className="panel settings-section-card">
          <div className="panel-header settings-section-header">
            <div>
              <span className="eyebrow">{t.modelManager}</span>
              <h3>{t.modelManager}</h3>
            </div>
            <button className="secondary-button slim-button" type="button" onClick={refreshModels} disabled={!!modelActionKey}>
              {t.refreshingModels}
            </button>
          </div>
          <div className="settings-model-grid">
            {models.map((model) => (
              <article key={model.key} className="model-card">
                <div className="panel-header model-card-header">
                  <div>
                    <h3>{model.title}</h3>
                    <p className="muted-text">{model.description}</p>
                  </div>
                  <span className={`badge ${model.status === "ready" ? "" : "muted"}`}>
                    {model.status === "ready" ? t.modelReady : t.modelMissing}
                  </span>
                </div>
                <div className="stack-list">
                  <div className="meta-block">
                    <strong>{model.repo_id}</strong>
                    <span className="muted-text">{t.modelPath}: {model.local_path}</span>
                  </div>
                  <div className="settings-model-actions settings-model-actions-inline">
                    <button
                      className="primary-button"
                      type="button"
                      onClick={() => handleModelDownload(model.key)}
                      disabled={modelActionKey === model.key}
                    >
                      {t.downloadModel}
                    </button>
                    <button
                      className="danger-button"
                      type="button"
                      onClick={() => handleModelDelete(model.key)}
                      disabled={modelActionKey === model.key}
                    >
                      {t.deleteModel}
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>
          {modelFeedback ? <p className="settings-feedback">{modelFeedback}</p> : null}
        </article>

      </div>
    </section>
  );
}
