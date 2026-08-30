// Next.js API Route - Value Bets
import { NextResponse } from "next/server";
import { TODAY_FIXTURES, TODAY_ODDS } from "@/lib/fixtures-data";
import { PredictionEngine } from "@/lib/prediction-engine";

const engine = new PredictionEngine();

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const minEv = parseFloat(searchParams.get("min_ev") || "0.02");
  const minConfidence = searchParams.get("min_confidence") || "MEDIUM";
  
  const allPredictions: Awaited<ReturnType<typeof engine.predictMatch>> = [];
  
  for (const fixture of TODAY_FIXTURES) {
    const odds = TODAY_ODDS[fixture.id] || null;
    const preds = await engine.predictMatch(fixture, odds || undefined);
    allPredictions.push(...preds);
  }
  
  const opportunities = allPredictions
    .filter(p => 
      p.status === "QUALIFIED_VALUE" &&
      (p.ev || 0) >= minEv &&
      (p.confidence === "HIGH" || (p.confidence === "MEDIUM" && minConfidence === "LOW"))
    )
    .sort((a, b) => (b.ev || 0) - (a.ev || 0));
  
  return NextResponse.json({
    count: opportunities.length,
    opportunities,
    filters: { min_ev: minEv, min_confidence: minConfidence },
  });
}
