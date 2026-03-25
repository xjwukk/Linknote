"use client";

import { useLocale } from "@/components/layout/locale-provider";

export function PageTitle({
  eyebrowKey,
  titleKey,
}: {
  eyebrowKey: "workspace" | "localConfig";
  titleKey: "pageTitleHistory" | "pageTitleSettings";
}) {
  const { t } = useLocale();

  return (
    <section className="page-title">
      <span className="eyebrow">{t[eyebrowKey]}</span>
      <h2>{t[titleKey]}</h2>
    </section>
  );
}

