import { CapabilityCards } from "@/components/home/capability-cards";
import { HeroInput } from "@/components/home/hero-input";
import { RecentTaskList } from "@/components/home/recent-task-list";
import { fetchTasks } from "@/lib/api";

export default async function HomePage() {
  const tasks = await fetchTasks();

  return (
    <div className="page-stack">
      <HeroInput />
      <CapabilityCards />
      <RecentTaskList tasks={tasks} />
    </div>
  );
}

