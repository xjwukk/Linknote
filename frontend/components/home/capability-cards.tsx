"use client";

import { useLocale } from "@/components/layout/locale-provider";

export function CapabilityCards() {
  const { t } = useLocale();
  const items = [
    {
      icon: "🧭",
      tone: "mint",
      title: t.providerRouting,
      description: t.providerRoutingDesc,
    },
    {
      icon: "📦",
      tone: "sand",
      title: t.originalExportCard,
      description: t.originalExportCardDesc,
    },
    {
      icon: "🧠",
      tone: "sky",
      title: t.studyPromptCard,
      description: t.studyPromptCardDesc,
    },
    {
      icon: "📝",
      tone: "ink",
      title: t.originalAsset,
      description: t.originalAssetDesc,
    },
  ];

  return (
    <section className="capability-grid">
      {items.map((item) => (
        <article key={item.title} className={`info-card tone-${item.tone}`}>
          <div className="card-kicker">
            <span className="card-icon">{item.icon}</span>
            <span className="badge muted">{item.title}</span>
          </div>
          <h3>{item.title}</h3>
          <p>{item.description}</p>
        </article>
      ))}
    </section>
  );
}
