// Next.js API Route - LongBet Generator
import { NextResponse } from "next/server";
import { TODAY_FIXTURES, TODAY_ODDS } from "@/lib/fixtures-data";
import { PredictionEngine } from "@/lib/prediction-engine";
import { LongBetOptimizer } from "@/lib/optimizer";

const engine = new PredictionEngine();
const optimizer = new LongBetOptimizer();

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const slipType = searchParams.get("slip_type") || "BALANCED";
  const minProbability = parseFloat(searchParams.get("min_probability") || "0.55");
  const maxSelections = parseInt(searchParams.get("max_selections") || "6");
  const minEv = parseFloat(searchParams.get("min_ev") || "0.02");
  
  const allPredictions: Awaited<ReturnType<typeof engine.predictMatch>> = [];
  
  for (const fixture of TODAY_FIXTURES) {
    const odds = TODAY_ODDS[fixture.id] || null;
    const preds = await engine.predictMatch(fixture, odds || undefined);
    allPredictions.push(...preds);
  }
  
  const slips = optimizer.optimize(allPredictions, TODAY_FIXTURES, {
    slipType: slipType as "CONSERVATIVE" | "BALANCED" | "VALUE" | "GOALS" | "CORNERS" | "CARDS",
    minProbability,
    maxSelections,
    minEv,
  });
  
  return NextResponse.json({
    slip_type: slipType,
    total_candidates: allPredictions.filter(p => p.status === "QUALIFIED_VALUE").length,
    slips,
    generated_at: new Date().toISOString(),
  });
}
