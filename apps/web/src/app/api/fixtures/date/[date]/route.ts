import { NextResponse } from "next/server";
import { TODAY_FIXTURES } from "@/lib/fixtures-data";

export async function GET(
  request: Request,
  { params }: { params: { date: string } }
) {
  const date = params.date;
  const fixtures = TODAY_FIXTURES.filter(f => f.kickoff.startsWith(date));
  const leagueSet = new Set<string>();
  fixtures.forEach(f => leagueSet.add(f.competition));
  const leagues = Array.from(leagueSet);
  
  return NextResponse.json({
    date,
    count: fixtures.length,
    leagues,
    fixtures,
  });
}
