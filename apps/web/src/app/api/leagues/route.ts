// Next.js API Route - Leagues
import { NextResponse } from "next/server";
import { COMPETITIONS } from "@/lib/fixtures-data";

export async function GET() {
  return NextResponse.json({
    leagues: COMPETITIONS,
  });
}
