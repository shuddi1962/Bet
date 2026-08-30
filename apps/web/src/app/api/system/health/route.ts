import { NextResponse } from "next/server";

export async function GET() {
  return NextResponse.json({
    status: "operational",
    version: "2.0.0",
    timestamp: new Date().toISOString(),
    data_sources: {
      allsportsapi: true,
      football_data_org: false,
      mock_source: false,
    },
    models_loaded: true,
    predictions_in_cache: 0,
    fixtures_in_cache: 0,
  });
}
