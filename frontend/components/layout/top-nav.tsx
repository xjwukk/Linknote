"use client";

import { useLocale } from "./locale-provider";

export function TopNav() {
  const { locale, setLocale, t } = useLocale();

  return (
    <header className="top-nav">
      <div className="brand">
        <span className="brand-mark">L</span>
        <div>
          <h1>Linknote</h1>
          <p>{t.navTagline}</p>
        </div>
      </div>
      <div className="nav-actions">
        <div className="locale-switch">
          <button
            type="button"
            className={locale === "zh" ? "locale-button active" : "locale-button"}
            onClick={() => setLocale("zh")}
          >
            中文
          </button>
          <button
            type="button"
            className={locale === "en" ? "locale-button active" : "locale-button"}
            onClick={() => setLocale("en")}
          >
            EN
          </button>
        </div>
        <div className="status-pill">{t.localMode}</div>
      </div>
    </header>
  );
}
