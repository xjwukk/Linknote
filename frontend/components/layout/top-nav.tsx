"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { useLocale } from "./locale-provider";

export function TopNav() {
  const { locale, setLocale, t } = useLocale();
  const pathname = usePathname();
  const navItems = [
    { href: "/" as const, label: t.workspace },
    { href: "/history" as const, label: t.history },
    { href: "/settings" as const, label: t.settings },
  ] as const;

  return (
    <header className="top-nav">
      <div className="brand">
        <span className="brand-mark">L</span>
        <div>
          <h1>Linknote</h1>
          <p>{t.navTagline}</p>
        </div>
      </div>
      <nav className="top-nav-links">
        {navItems.map((item) => {
          const isActive =
            item.href === "/"
              ? pathname === "/"
              : pathname === item.href || pathname.startsWith(`${item.href}/`);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={isActive ? "nav-link active" : "nav-link"}
            >
              {item.label}
            </Link>
          );
        })}
      </nav>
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
