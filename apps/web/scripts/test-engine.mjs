// Football Intelligence - Test Script
// Run with: node --experimental-specifier-resolution=node scripts/test-engine.mjs

import { PredictionEngine } from "../src/lib/prediction-engine.js";
import { LongBetOptimizer } from "../src/lib/optimizer.js";
import { TODAY_FIXTURES, TODAY_ODDS } from "../src/lib/fixtures-data.js";

async function testPredictionEngine() {
  console.log("=== Testing Prediction Engine ===\n");
  
  const engine = new PredictionEngine();
  
  // Test prediction for Man City vs Liverpool
  const fixture = TODAY_FIXTURES[0];
  console.log(`Fixture: ${fixture.home_team} vs ${fixture.away_team}`);
  console.log(`Competition: ${fixture.competition}`);
  console.log(`Kickoff: ${fixture.kickoff}\n`);
  
  const predictions = await engine.predictMatch(fixture, TODAY_ODDS[fixture.id] || undefined);
  
  console.log("Key Predictions:");
  const keyMarkets = ["HOME_WIN", "DRAW", "AWAY_WIN", "OVER_25", "BTTS_YES"];
  for (const p of predictions) {
    if (keyMarkets.includes(p.market)) {
      console.log(`  ${p.selection}: ${(p.calibrated_probability * 100).toFixed(1)}% | Fair: ${p.fair_odds.toFixed(2)} | Market: ${p.market_odds?.toFixed(2) || "N/A"}`);
      if (p.status !== "MONITOR") {
        console.log(`    Status: ${p.status} | Confidence: ${p.confidence} | Quality: ${p.data_quality}`);
      }
    }
  }
  
  return predictions;
}

async function testLongBetOptimizer(predictions) {
  console.log("\n=== Testing LongBet Optimizer ===\n");
  
  const optimizer = new LongBetOptimizer();
  
  const slips = optimizer.optimize(predictions, TODAY_FIXTURES, {
    slipType: "BALANCED",
    minProbability: 0.55,
    maxSelections: 5,
  });
  
  if (slips.length > 0) {
    const slip = slips[0];
    console.log(`Generated ${slips.length} slip(s)`);
    console.log(`Slip ID: ${slip.slip_id}`);
    console.log(`Selections: ${slip.n_selections}`);
    console.log(`Joint Probability: ${(slip.joint_probability * 100).toFixed(1)}%`);
    console.log(`Combined Odds: ${slip.combined_odds.toFixed(2)}x`);
    console.log(`Expected Value: ${(slip.expected_value * 100).toFixed(1)}%`);
    console.log(`Risk: ${slip.risk}`);
    
    if (slip.warnings.length > 0) {
      console.log("\nWarnings:");
      for (const w of slip.warnings) {
        console.log(`  - ${w}`);
      }
    }
    
    console.log("\nSelections:");
    for (const s of slip.selections) {
      console.log(`  ${s.match} - ${s.selection} (${(s.probability * 100).toFixed(1)}% @ ${s.odds.toFixed(2)})`);
    }
  } else {
    console.log("No LongBet slips generated (insufficient qualifying predictions)");
  }
  
  return slips;
}

async function testFixturesData() {
  console.log("\n=== Testing Fixtures Data ===\n");
  
  console.log(`Total fixtures: ${TODAY_FIXTURES.length}`);
  
  const byCompetition = {};
  for (const f of TODAY_FIXTURES) {
    if (!byCompetition[f.competition]) {
      byCompetition[f.competition] = [];
    }
    byCompetition[f.competition].push(f);
  }
  
  console.log("\nFixtures by Competition:");
  for (const [comp, fixtures] of Object.entries(byCompetition)) {
    console.log(`  ${comp}: ${fixtures.length} matches`);
  }
  
  const now = new Date();
  const todayUTC = now.toISOString().split("T")[0];
  const todayFixtures = TODAY_FIXTURES.filter(f => f.kickoff.startsWith(todayUTC));
  console.log(`\nToday's fixtures (${todayUTC}): ${todayFixtures.length}`);
}

async function main() {
  console.log("⚽ Football Intelligence Engine - Test Suite");
  console.log("=".repeat(50));
  console.log(`Date: ${new Date().toISOString()}\n`);
  
  await testFixturesData();
  
  const predictions = await testPredictionEngine();
  
  if (predictions.length > 0) {
    await testLongBetOptimizer(predictions);
  }
  
  console.log("\n" + "=".repeat(50));
  console.log("Test complete!");
}

main().catch(console.error);
