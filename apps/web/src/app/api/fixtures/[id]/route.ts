import { NextResponse } from "next/server";
import { TODAY_FIXTURES } from "@/lib/fixtures-data";

export async function GET(
  request: Request,
  { params }: { params: { id: string } }
) {
  const fixture = TODAY_FIXTURES.find(f => f.id === params.id);
  
  if (!fixture) {
    return NextResponse.json({ error: "Fixture not found" }, { status: 404 });
  }
  
  return NextResponse.json(fixture);
}
