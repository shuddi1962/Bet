// Next.js API Route - System Health
import { NextResponse } from "next/server";
import { DATA_SOURCES } from "@/lib/fixtures-data";

export async function GET() {
  const dataSources: Record<string, boolean> = {};
  for (const source of DATA_SOURCES) {
    dataSources[source.name] = source.status;
  }
  
  return NextResponse.json({
    status: "healthy",
    version: "1.0.0",
    timestamp: new Date().toISOString(),
    ai_gateway: {
      configured: true,
      total_candidates: 7,
      session_stats: { total: 0, success: 0 },
    },
    data_sources: dataSources,
    models_loaded: true,
    predictions_in_cache: 0,
    fixtures_in_cache: 0,
  });
}
