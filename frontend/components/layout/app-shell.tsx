import { ReactNode } from "react";

import { LocaleProvider } from "./locale-provider";
import { TopNav } from "./top-nav";

export function AppShell({ children }: { children: ReactNode }) {
  return (
    <LocaleProvider>
      <div className="app-shell">
        <TopNav />
        <main>{children}</main>
      </div>
    </LocaleProvider>
  );
}
