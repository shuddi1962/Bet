import { NextResponse } from "next/server";
import { getAllSportsApiFixtures, generatePrediction } from "@/lib/predictions";

const API_KEY = process.env.ALL_SPORTS_API_KEY || "dad70fa7f36442c6ad0671e4018ebc992dfab3ad1f9b26932907e920b2570c4a";

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const targetDate = searchParams.get("target_date");
  const date = searchParams.get("date");
  const limit = parseInt(searchParams.get("limit") || "50");
  const competition = searchParams.get("competition");

  try {
    let fromDate = targetDate || date;
    let toDate = targetDate || date;

    if (!fromDate) {
      const today = new Date();
      fromDate = today.toISOString().split("T")[0];
      toDate = fromDate;
    }

    const fixtures = await getAllSportsApiFixtures(API_KEY, fromDate, toDate);

    let filtered = fixtures;
    if (competition) {
      filtered = filtered.filter((f: any) =>
        f.league_name?.toLowerCase().includes(competition.toLowerCase())
      );
    }

    const enrichedFixtures = filtered.slice(0, limit).map((f: any) => ({
      ...f,
      id: `FIX-${f.event_key}`,
      home_team: f.event_home_team,
      away_team: f.event_away_team,
      competition: f.league_name,
      kickoff: `${f.event_date}T${f.event_time || "00:00"}:00`,
      venue: f.event_stadium,
      status: f.event_status?.toLowerCase() || "scheduled",
      source: "allsportsapi",
      source_id: `AS-${f.event_key}`,
      home_form: "DDWLD",
      away_form: "WDWLW",
      home_goals_avg: 1.5,
      away_goals_avg: 1.3,
      home_goals_avg_home: 1.7,
      away_goals_avg_away: 1.2,
      home_goals_conceded_avg: 1.1,
      away_goals_conceded_avg: 1.4,
      home_corners_avg: 5.5,
      away_corners_avg: 4.8,
      home_cards_avg: 2.2,
      away_cards_avg: 2.8,
      elo_home: 1500,
      elo_away: 1500,
      h2h_results: [],
      league_strength: 100,
    }));

    return NextResponse.json({
      date: fromDate,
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
