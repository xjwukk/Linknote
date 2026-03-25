import { SettingsForm } from "@/components/settings/settings-form";
import { PageTitle } from "@/components/ui/page-title";
import { fetchSettings } from "@/lib/api";

export default async function SettingsPage() {
  const settings = await fetchSettings();
  return (
    <div className="page-stack">
      <PageTitle eyebrowKey="localConfig" titleKey="pageTitleSettings" />
      <SettingsForm settings={settings} />
    </div>
  );
}
