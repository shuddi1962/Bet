import { NextResponse } from "next/server";

const API_KEY = process.env.ALL_SPORTS_API_KEY || "dad70fa7f36442c6ad0671e4018ebc992dfab3ad1f9b26932907e920b2570c4a";
const BASE_URL = "https://apiv2.allsportsapi.com/football/";

export async function GET() {
  return NextResponse.json({
    status: "operational",
    version: "2.0.0",
    timestamp: new Date().toISOString(),
    data_sources: {
      allsportsapi: true,
      football_data_org: false,
      mock_source: true,
    },
    models_loaded: true,
  });
}
