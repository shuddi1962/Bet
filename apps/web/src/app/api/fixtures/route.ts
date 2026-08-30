import { NextResponse } from "next/server";
import { getAllSportsApiFixtures, generatePredictions } from "@/lib/predictions";

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const date = searchParams.get("date") || searchParams.get("target_date");
  const limit = parseInt(searchParams.get("limit") || "50");
  const competition = searchParams.get("competition");

  try {
    const targetDate = date || new Date().toISOString().split("T")[0];
    
    const fixtures = await getAllSportsApiFixtures(
      process.env.ALL_SPORTS_API_KEY || "dad70fa7f36442c6ad0671e4018ebc992dfab3ad1f9b26932907e920b2570c4a",
      targetDate
    );

    let filtered = fixtures;
    if (competition) {
      filtered = filtered.filter((f: any) =>
        f.league_name?.toLowerCase().includes(competition.toLowerCase())
      );
    }

    const enrichedFixtures = filtered.slice(0, limit).map((f: any) => {
      const predictions = generatePredictions(f);
      const homeWin = predictions.find((p: any) => p.market === "HOME_WIN");
      const over25 = predictions.find((p: any) => p.market === "OVER_25");
      const bttsYes = predictions.find((p: any) => p.market === "BTTS_YES");

      return {
        id: `FIX-${f.event_key}`,
        home_team: f.event_home_team,
        away_team: f.event_away_team,
        competition: f.league_name,
        country: f.country_name,
        kickoff: `${f.event_date}T${f.event_time || "15:00"}:00`,
        venue: f.event_stadium || "",
        status: f.event_status?.toLowerCase() || "scheduled",
        source: "allsportsapi",
        home_form: "DDWLD",
        away_form: "WDWLW",
        home_goals_avg: 1.5,
        away_goals_avg: 1.3,
        elo_home: 1500,
        elo_away: 1500,
        predictions: {
          home_win_prob: homeWin?.calibrated_probability || 0,
          draw_prob: predictions.find((p: any) => p.market === "DRAW")?.calibrated_probability || 0,
          away_win_prob: predictions.find((p: any) => p.market === "AWAY_WIN")?.calibrated_probability || 0,
          over_25_prob: over25?.calibrated_probability || 0,
          btts_yes_prob: bttsYes?.calibrated_probability || 0,
        },
      };
    });

    return NextResponse.json({
      date: targetDate,
      count: enrichedFixtures.length,
      fixtures: enrichedFixtures,
    });
  } catch (error: any) {
    return NextResponse.json(
      { error: "Failed to fetch fixtures", message: error.message },
      { status: 500 }
    );
  }
}
