import { NextResponse } from "next/server";
import { getAllSportsApiFixtures, generatePredictions } from "@/lib/predictions";

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const date = searchParams.get("date") || searchParams.get("target_date");
  const limit = parseInt(searchParams.get("limit") || "50");

  try {
    const targetDate = date || new Date().toISOString().split("T")[0];
    const fixtures = await getAllSportsApiFixtures(
      process.env.ALL_SPORTS_API_KEY || "dad70fa7f36442c6ad0671e4018ebc992dfab3ad1f9b26932907e920b2570c4a",
      targetDate
    );

    const predictions = fixtures.slice(0, limit).flatMap((f: any) => 
      generatePredictions(f).map((p: any) => ({
        ...p,
        fixture_id: `FIX-${f.event_key}`,
        home_team: f.event_home_team,
        away_team: f.event_away_team,
        match: `${f.event_home_team} vs ${f.event_away_team}`,
        competition: f.league_name,
      }))
    );

    // Sort by EV (best value first)
    const qualified = predictions
      .filter((p: any) => p.status === "QUALIFIED_VALUE")
      .sort((a: any, b: any) => (b.ev || 0) - (a.ev || 0))
      .slice(0, 20);

    return NextResponse.json({
      date: targetDate,
      predictions: qualified,
      count: qualified.length,
    });
  } catch (error: any) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}

export async function POST(request: Request) {
  try {
    const body = await request.json();
    const { fixture, markets } = body;

    if (!fixture) {
      return NextResponse.json({ error: "fixture required" }, { status: 400 });
    }

    const predictions = generatePredictions(fixture);

    let filtered = predictions;
    if (markets && Array.isArray(markets)) {
      filtered = predictions.filter((p) => markets.includes(p.market));
    }

    return NextResponse.json({
      fixture,
      predictions: filtered,
      timestamp: new Date().toISOString(),
    });
  } catch (error: any) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}
