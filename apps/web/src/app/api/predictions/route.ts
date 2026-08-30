// Next.js API Route - Predictions Engine
import { NextResponse } from "next/server";
import { TODAY_FIXTURES, TODAY_ODDS } from "@/lib/fixtures-data";
import { PredictionEngine } from "@/lib/prediction-engine";

const engine = new PredictionEngine();

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const market = searchParams.get("market");
  const minProb = parseFloat(searchParams.get("min_prob") || "0.5");
  const limit = parseInt(searchParams.get("limit") || "50");
  
  const allPredictions: ReturnType<typeof engine.predictMatch>[] = [];
  
  for (const fixture of TODAY_FIXTURES) {
    const odds = TODAY_ODDS[fixture.id] || null;
    const preds = await engine.predictMatch(fixture, odds || undefined);
    allPredictions.push(...preds);
  }
  
  let filtered = allPredictions;
  
  if (market) {
    filtered = filtered.filter(p => p.market === market);
  }
  
  filtered = filtered.filter(p => p.calibrated_probability >= minProb);
  filtered.sort((a, b) => b.calibrated_probability - a.calibrated_probability);
  filtered = filtered.slice(0, limit);
  
  return NextResponse.json({
    count: filtered.length,
    predictions: filtered,
    generated_at: new Date().toISOString(),
  });
}
