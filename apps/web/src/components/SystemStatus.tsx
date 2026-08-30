"use client";

import { useQuery } from "@tanstack/react-query";
import { healthApi } from "@/lib/api";
import { Activity } from "lucide-react";

export default function SystemStatus() {
  const { data: health } = useQuery({
    queryKey: ["health"],
    queryFn: healthApi.get,
    refetchInterval: 30000,
  });

  const ok = health?.status === "operational";
  return (
    <div className="flex items-center gap-2 text-xs">
      <div className={`flex items-center gap-1.5 ${ok ? "text-emerald-400" : "text-red-400"}`}>
        <Activity className={`w-3 h-3 ${ok ? "animate-pulse" : ""}`} />
        <span className="font-medium">{ok ? "ONLINE" : "OFFLINE"}</span>
      </div>
      {health?.ai_gateway?.configured && (
        <span className="text-muted-foreground font-mono">• AI OK</span>
      )}
      {health?.predictions_in_cache !== undefined && health.predictions_in_cache > 0 && (
        <span className="text-muted-foreground font-mono">
          • {health.predictions_in_cache} predictions
        </span>
      )}
    </div>
  );
}
