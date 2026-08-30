import { NextResponse } from "next/server";
import { getAllSportsApiFixtures, getH2HData, generatePredictions } from "@/lib/predictions";

export async function GET(
  request: Request,
  { params }: { params: { id: string } }
) {
  const fixtureId = params.id;

  try {
    const today = new Date().toISOString().split("T")[0];
    const fixtures = await getAllSportsApiFixtures(
      process.env.ALL_SPORTS_API_KEY || "dad70fa7f36442c6ad0671e4018ebc992dfab3ad1f9b26932907e920b2570c4a",
      today
    );

    const fixture = fixtures.find((f: any) => `FIX-${f.event_key}` === fixtureId);

    if (!fixture) {
      return NextResponse.json({ error: "Fixture not found" }, { status: 404 });
    }

    // Get H2H data
    const h2h = await getH2HData(
      process.env.ALL_SPORTS_API_KEY || "dad70fa7f36442c6ad0671e4018ebc992dfab3ad1f9b26932907e920b2570c4a",
      fixture.home_team_key,
      fixture.away_team_key
    );

    // Calculate H2H stats
    const h2hMatches = h2h.H2H || [];
    let homeWins = 0, awayWins = 0, draws = 0;
    let homeGoals = 0, awayGoals = 0;
    let over15Count = 0, over25Count = 0, bttsYes = 0;

    h2hMatches.forEach((m: any) => {
      const result = m.event_final_result || "";
      if (result.includes("-")) {
        const parts = result.split("-").map((p: string) => parseInt(p.trim()));
        if (parts.length === 2) {
          homeGoals += parts[0];
          awayGoals += parts[1];
          if (parts[0] > parts[1]) homeWins++;
          else if (parts[1] > parts[0]) awayWins++;
          else draws++;
          if (parts[0] + parts[1] > 1.5) over15Count++;
          if (parts[0] + parts[1] > 2.5) over25Count++;
          if (parts[0] > 0 && parts[1] > 0) bttsYes++;
        }
      }
    });

    const total = h2hMatches.length || 1;

    // Generate predictions
    const predictions = generatePredictions(fixture);

    return NextResponse.json({
      fixture: {
        id: fixtureId,
        home_team: fixture.event_home_team,
        away_team: fixture.event_away_team,
        competition: fixture.league_name,
        kickoff: `${fixture.event_date}T${fixture.event_time || "15:00"}:00`,
        venue: fixture.event_stadium,
        status: fixture.event_status,
        source: "allsportsapi",
        home_form: "DDWLD",
        away_form: "WDWLW",
        home_team_id: fixture.home_team_key,
        away_team_id: fixture.away_team_key,
      },
      h2h_stats: {
        total_matches: total,
        home_wins: homeWins,
        away_wins: awayWins,
        draws: draws,
        home_win_pct: Math.round((homeWins / total) * 100),
        draw_pct: Math.round((draws / total) * 100),
        away_win_pct: Math.round((awayWins / total) * 100),
        total_goals: { home: homeGoals, away: awayGoals },
        avg_goals: ((homeGoals + awayGoals) / total).toFixed(2),
        over_15_pct: Math.round((over15Count / total) * 100),
        over_25_pct: Math.round((over25Count / total) * 100),
        btts_yes_pct: Math.round((bttsYes / total) * 100),
      },
      predictions,
      recent_matches: h2hMatches.slice(0, 10),
    });
  } catch (error: any) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}
