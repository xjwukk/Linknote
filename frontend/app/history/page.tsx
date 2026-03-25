import { HistoryTable } from "@/components/history/history-table";
import { PageTitle } from "@/components/ui/page-title";
import { fetchTasks } from "@/lib/api";

export default async function HistoryPage() {
  const tasks = await fetchTasks();
  return (
    <div className="page-stack">
      <PageTitle eyebrowKey="workspace" titleKey="pageTitleHistory" />
      <HistoryTable tasks={tasks} />
    </div>
  );
}
