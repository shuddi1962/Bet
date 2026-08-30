import { NextResponse } from "next/server";
import { TODAY_FIXTURES } from "@/lib/fixtures-data";

export async function GET(
  request: Request,
  { params }: { params: { date: string } }
) {
  const date = params.date;
  const fixtures = TODAY_FIXTURES.filter(f => f.kickoff.startsWith(date));
  const leagues = [...new Set(fixtures.map(f => f.competition))];
  
  return NextResponse.json({
    date,
    count: fixtures.length,
    leagues,
    fixtures,
  });
}
