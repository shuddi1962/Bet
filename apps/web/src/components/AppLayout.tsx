"use client";

import Navigation from "@/components/Navigation";
import SystemStatus from "@/components/SystemStatus";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen flex flex-col">
      <Navigation />
      <main className="flex-1 container mx-auto px-4 py-6">{children}</main>
      <footer className="border-t border-border bg-card/30 mt-12">
        <div className="container mx-auto px-4 py-4 flex items-center justify-between text-xs text-muted-foreground">
          <span className="font-mono">Football Intelligence Platform • v2.0</span>
          <SystemStatus />
        </div>
      </footer>
    </div>
  );
}
