import { NextResponse } from "next/server";
import { getAllSportsApiLivescore } from "@/lib/predictions";

export async function GET(request: Request) {
  try {
    const apiKey = process.env.ALL_SPORTS_API_KEY || "";
    const fixtures = await getAllSportsApiLivescore(apiKey);

    return NextResponse.json({
      count: fixtures.length,
      fixtures: fixtures.slice(0, 30),
    });
  } catch (error: any) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}
