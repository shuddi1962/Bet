"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { TrendingUp, Calendar, Brain, BarChart3, Layers, Activity, Settings, Cpu } from "lucide-react";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/", label: "Dashboard", icon: TrendingUp },
  { href: "/fixtures", label: "Fixtures", icon: Calendar },
  { href: "/predictions", label: "Predictions", icon: Brain },
  { href: "/value", label: "Value", icon: BarChart3 },
  { href: "/longbet", label: "LongBet", icon: Layers },
  { href: "/models", label: "Models", icon: Cpu },
  { href: "/health", label: "AI Monitor", icon: Activity },
];

export default function Navigation() {
  const pathname = usePathname();
  return (
    <header className="border-b border-border bg-card/60 backdrop-blur-md sticky top-0 z-50">
      <div className="container mx-auto px-4">
        <div className="flex items-center justify-between h-16">
          <Link href="/" className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-gradient-to-br from-primary to-emerald-600 flex items-center justify-center shadow-lg shadow-primary/20">
              <TrendingUp className="w-5 h-5 text-background" />
            </div>
            <div>
              <h1 className="text-base font-bold tracking-tight">Football Intelligence</h1>
              <p className="text-[10px] text-muted-foreground font-mono">v2.0 • MATCH DAY TERMINAL</p>
            </div>
          </Link>
          <nav className="flex items-center gap-1">
            {NAV.map((item) => {
              const Icon = item.icon;
              const isActive = pathname === item.href || (item.href !== "/" && pathname?.startsWith(item.href));
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={cn(
                    "flex items-center gap-2 px-3 py-1.5 rounded-md text-sm font-medium transition-all",
                    isActive
                      ? "bg-primary/15 text-primary border border-primary/30"
                      : "text-muted-foreground hover:text-foreground hover:bg-secondary"
                  )}
                >
                  <Icon className="w-4 h-4" />
                  <span className="hidden md:inline">{item.label}</span>
                </Link>
              );
            })}
          </nav>
        </div>
      </div>
    </header>
  );
}
