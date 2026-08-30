import { NextResponse } from "next/server";
import { getAllSportsApiLeagues } from "@/lib/predictions";

export async function GET() {
  try {
    const leagues = await getAllSportsApiLeagues(
      process.env.ALL_SPORTS_API_KEY || "dad70fa7f36442c6ad0671e4018ebc992dfab3ad1f9b26932907e920b2570c4a"
    );

    return NextResponse.json({
      count: leagues.length,
      leagues: leagues.map((l: any) => ({
        name: l.league_name,
        country: l.country_name,
        key: l.league_key,
        logo: l.league_logo,
      })),
    });
  } catch (error: any) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}
