// Next.js API Route - Teams
import { NextResponse } from "next/server";
import { TODAY_FIXTURES } from "@/lib/fixtures-data";

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const search = searchParams.get("search");
  
  const teamMap = new Map<string, { name: string; competition: string; elo: number }>();
  
  for (const fixture of TODAY_FIXTURES) {
    if (!teamMap.has(fixture.home_team)) {
      teamMap.set(fixture.home_team, {
        name: fixture.home_team,
        competition: fixture.competition,
        elo: fixture.elo_home,
      });
    }
    if (!teamMap.has(fixture.away_team)) {
      teamMap.set(fixture.away_team, {
        name: fixture.away_team,
        competition: fixture.competition,
        elo: fixture.elo_away,
      });
    }
  }
  
  let teams = Array.from(teamMap.values());
  if (search) {
    teams = teams.filter(t => t.name.toLowerCase().includes(search.toLowerCase()));
  }
  
  return NextResponse.json({
    count: teams.length,
    teams,
  });
}
