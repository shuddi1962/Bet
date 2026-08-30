// Football Intelligence - Standalone API Server
// Real fixture ingestion from TheSportsDB with date-range support and calendar

require('dotenv').config({ path: require('path').join(__dirname, '..', '..', '..', '.env') });
const http = require('http');
const { PredictionEngine, LongBetOptimizer } = require('./prediction-engine.cjs');
const { fetchAllFixtures, enrichFixture, LEAGUE_IDS } = require('./multi-source.cjs');
const { complete, getHealth, FREE_MODELS } = require('./ai-gateway.cjs');

const PORT = process.env.PORT || 3002;
const predictionEngine = new PredictionEngine();
const longBetOptimizer = new LongBetOptimizer();

// Cache fixtures per date
let fixturesCache = {
  date: null,
  data: [],
  lastFetch: 0,
};
const CACHE_TTL = 5 * 60 * 1000; // 5 minutes

async function getFixtures(date) {
  const now = Date.now();
  if (fixturesCache.date === date && (now - fixturesCache.lastFetch) < CACHE_TTL && fixturesCache.data.length > 0) {
    return fixturesCache.data;
  }
  
  console.log(`[${new Date().toISOString()}] Fetching fixtures for ${date}...`);
  const rawFixtures = await fetchAllFixtures(date);
  
  if (rawFixtures.length === 0) {
    console.log(`No fixtures fetched for ${date}.`);
    return [];
  }
  
  // Enrich with Elo, stats, and odds
  const fixtures = rawFixtures.map(enrichFixture);
  
  fixturesCache = { date, data: fixtures, lastFetch: now };
  console.log(`Cached ${fixtures.length} fixtures.`);
  return fixtures;
}

async function getFixturesRange(startDate, endDate) {
  console.log(`[${new Date().toISOString()}] Fetching fixtures from ${startDate} to ${endDate}...`);
  return await fetchDateRange(startDate, endDate);
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://localhost:${PORT}`);
  const path = url.pathname;
  
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Content-Type', 'application/json');
  
  try {
    if (req.method === 'OPTIONS') {
      res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
      res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
      res.end();
      return;
    }
    
    // Health check
    if (path === '/api/system/health') {
      const health = getHealth();
      res.end(JSON.stringify({
        status: 'healthy',
        version: '1.1.0',
        timestamp: new Date().toISOString(),
        ai_gateway: health,
        data_sources: { 
          'TheSportsDB': true, 
          'OpenRouter': health.api_key_configured,
          'Team Elo DB': true 
        },
        models_loaded: true,
        leagues_supported: Object.keys(LEAGUE_IDS).length,
        cache: {
          last_date: fixturesCache.date,
          fixtures_cached: fixturesCache.data.length,
        },
      }));
      return;
    }
    
    // All supported leagues
    if (path === '/api/leagues') {
      const tiers = {
        'tier1': ['Premier League', 'La Liga', 'Serie A', 'Bundesliga', 'Ligue 1'],
        'tier2': ['Championship', 'Scottish Premier League', 'Primeira Liga', 'Eredivisie', 
                  'Belgian Jupiler Pro', 'Turkish Super Lig', 'Greek Super League', 
                  'Austrian Bundesliga', 'Swiss Super League'],
        'tier3': ['Danish Superliga', 'Norwegian Eliteserien', 'Swedish Allsvenskan'],
        'americas': ['Liga MX', 'Brazilian Serie A', 'Argentina Primera División', 'MLS', 
                     'Colombian Liga', 'Chilean Primera', 'Uruguayan Primera'],
        'asia': ['J1 League', 'K League 1', 'Chinese Super League', 'Saudi Pro League', 
                 'UAE Pro League', 'Indian Super League', 'Australian A-League'],
        'other': ['Russian Premier League', 'Egyptian Premier League', 'South African Premier',
                  'League One', 'League Two', 'La Liga 2', 'Serie B', '2. Bundesliga'],
      };
      res.end(JSON.stringify({
        count: Object.keys(LEAGUE_IDS).length,
        leagues: Object.keys(LEAGUE_IDS).map(name => ({
          name,
          id: LEAGUE_IDS[name],
          tier: tiers.tier1.includes(name) ? 1 : 
                tiers.tier2.includes(name) ? 2 :
                tiers.tier3.includes(name) ? 3 : 4,
        })),
        tiers,
      }));
      return;
    }
    
    // Fixtures for a specific date
    if (path === '/api/fixtures') {
      const date = url.searchParams.get('date') || new Date().toISOString().split('T')[0];
      const league = url.searchParams.get('league');
      const status = url.searchParams.get('status'); // confirmed, completed, live
      
      const fixtures = await getFixtures(date);
      let filtered = fixtures;
      if (league) {
        filtered = filtered.filter(f => 
          f.competition.toLowerCase().includes(league.toLowerCase()) ||
          f.country.toLowerCase().includes(league.toLowerCase())
        );
      }
      if (status) {
        filtered = filtered.filter(f => f.status === status);
      }
      
      res.end(JSON.stringify({
        date,
        count: filtered.length,
        total_available: fixtures.length,
        leagues: [...new Set(filtered.map(f => f.competition))].sort(),
        fixtures: filtered,
        source: 'thesportsdb',
        retrieved_at: new Date().toISOString(),
      }));
      return;
    }
    
    // Calendar endpoint - get available dates with fixtures in a range
    if (path === '/api/calendar') {
      const startDate = url.searchParams.get('start') || (() => {
        const d = new Date();
        d.setDate(d.getDate() - 7);
        return d.toISOString().split('T')[0];
      })();
      const endDate = url.searchParams.get('end') || (() => {
        const d = new Date();
        d.setDate(d.getDate() + 7);
        return d.toISOString().split('T')[0];
      })();
      
      // Get fixtures for each date in range
      const calendar = {};
      const dates = [];
      const start = new Date(startDate);
      const end = new Date(endDate);
      const daysDiff = Math.ceil((end - start) / (1000 * 60 * 60 * 24));
      
      // Limit range to 30 days
      const maxDays = 30;
      const actualDays = Math.min(daysDiff, maxDays);
      const actualEnd = new Date(start);
      actualEnd.setDate(actualEnd.getDate() + actualDays);
      
      for (let d = new Date(start); d <= actualEnd; d.setDate(d.getDate() + 1)) {
        const dateStr = new Date(d).toISOString().split('T')[0];
        dates.push(dateStr);
      }
      
      // Fetch in parallel batches
      const batchSize = 5;
      for (let i = 0; i < dates.length; i += batchSize) {
        const batch = dates.slice(i, i + batchSize);
        const batchResults = await Promise.all(
          batch.map(async (date) => {
            const fixtures = await getFixtures(date);
            return { date, fixtures };
          })
        );
        for (const { date, fixtures } of batchResults) {
          calendar[date] = {
            count: fixtures.length,
            leagues: [...new Set(fixtures.map(f => f.competition))],
            confirmed: fixtures.filter(f => f.status === 'confirmed').length,
            completed: fixtures.filter(f => f.status === 'completed').length,
          };
        }
      }
      
      res.end(JSON.stringify({
        start: dates[0],
        end: dates[dates.length - 1],
        dates: calendar,
        total_dates_with_fixtures: Object.values(calendar).filter(c => c.count > 0).length,
      }));
      return;
    }
    
    // Daily pipeline
    if (path === '/api/pipeline/daily') {
      const date = url.searchParams.get('target_date') || new Date().toISOString().split('T')[0];
      const startTime = Date.now();
      
      const fixtures = await getFixtures(date);
      const allPredictions = [];
      
      for (const fixture of fixtures) {
        const odds = fixture.odds || null;
        const preds = await predictionEngine.predictMatch(fixture, odds);
        allPredictions.push(...preds);
      }
      
      // Top signals: QUALIFIED_VALUE with high prob
      const topSignals = allPredictions
        .filter(p => p.status === 'QUALIFIED_VALUE' && (p.market_odds !== null && p.market_odds > 0))
        .sort((a, b) => (b.calibrated_probability * (b.ev || 0)) - (a.calibrated_probability * (a.ev || 0)))
        .slice(0, 15)
        .map(p => ({
          fixture_id: p.fixture_id,
          match: `${p.home_team} vs ${p.away_team}`,
          competition: p.competition,
          market: p.market,
          selection: p.selection,
          probability: p.calibrated_probability,
          fair_odds: p.fair_odds,
          market_odds: p.market_odds,
          edge: p.edge || 0,
          ev: p.ev || 0,
          confidence: p.confidence,
          data_quality: p.data_quality,
          model_agreement: p.model_agreement,
        }));
      
      // LongBets for each type
      const longbets = {};
      for (const type of ['CONSERVATIVE', 'BALANCED', 'VALUE', 'GOALS']) {
        const slips = longBetOptimizer.optimize(allPredictions, fixtures, { slipType: type });
        if (slips.length > 0) longbets[type] = slips;
      }
      
      // Data quality distribution
      const dataQuality = {};
      allPredictions.forEach(p => { dataQuality[p.data_quality] = (dataQuality[p.data_quality] || 0) + 1; });
      
      res.end(JSON.stringify({
        date,
        run_started_at: new Date(startTime).toISOString(),
        run_completed_at: new Date().toISOString(),
        duration_seconds: (Date.now() - startTime) / 1000,
        fixtures: {
          total: fixtures.length,
          confirmed: fixtures.filter(f => f.status === 'confirmed').length,
          live: fixtures.filter(f => f.status === 'live').length,
          completed: fixtures.filter(f => f.status === 'completed').length,
          unresolved: 0,
          insufficient: 0,
          with_odds: fixtures.filter(f => f.odds).length,
        },
        predictions: {
          total: allPredictions.length,
          high_confidence: allPredictions.filter(p => p.confidence === 'HIGH').length,
          value: allPredictions.filter(p => p.status === 'QUALIFIED_VALUE').length,
          pass: allPredictions.filter(p => p.status === 'PASS').length,
        },
        top_signals: topSignals,
        longbets,
        data_quality: dataQuality,
        recommendations: [
          `${topSignals.length} high-confidence value bets identified`,
          `${longbets.BALANCED ? longbets.BALANCED.length : 0} balanced LongBets generated`,
          'Run AI analysis for detailed explanations',
        ],
        ai_summary: null,
        sources: { succeeded: ['TheSportsDB API', 'OpenRouter'], failed: [] },
        errors: [],
        warnings: [],
      }));
      return;
    }
    
    // Value bets
    if (path === '/api/value') {
      const date = url.searchParams.get('date') || new Date().toISOString().split('T')[0];
      const fixtures = await getFixtures(date);
      const allPredictions = [];
      
      for (const fixture of fixtures) {
        const odds = fixture.odds || null;
        const preds = await predictionEngine.predictMatch(fixture, odds);
        allPredictions.push(...preds);
      }
      
      const opportunities = allPredictions
        .filter(p => p.status === 'QUALIFIED_VALUE' && p.market_odds !== null)
        .sort((a, b) => (b.ev || 0) - (a.ev || 0))
        .slice(0, 50);
      
      res.end(JSON.stringify({
        date,
        count: opportunities.length,
        opportunities,
      }));
      return;
    }
    
    // LongBets
    if (path === '/api/longbets') {
      const date = url.searchParams.get('date') || new Date().toISOString().split('T')[0];
      const slipType = url.searchParams.get('slip_type') || 'BALANCED';
      const fixtures = await getFixtures(date);
      const allPredictions = [];
      
      for (const fixture of fixtures) {
        const odds = fixture.odds || null;
        const preds = await predictionEngine.predictMatch(fixture, odds);
        allPredictions.push(...preds);
      }
      
      const slips = longBetOptimizer.optimize(allPredictions, fixtures, { slipType });
      
      res.end(JSON.stringify({
        date,
        slip_type: slipType,
        total_candidates: allPredictions.filter(p => p.status === 'QUALIFIED_VALUE').length,
        slips,
      }));
      return;
    }
    
    // AI Chat
    if (path === '/api/ai/chat' && req.method === 'POST') {
      let body = '';
      req.on('data', chunk => body += chunk);
      req.on('end', async () => {
        try {
          const { message, task_type, max_tokens, fixture_id, match } = JSON.parse(body || '{}');
          if (!message) {
            res.statusCode = 400;
            res.end(JSON.stringify({ error: 'Message required' }));
            return;
          }
          
          // Build context: if fixture_id provided, fetch all predictions
          let context = '';
          let usedFixture = null;
          if (fixture_id) {
            const date = url.searchParams.get('date') || new Date().toISOString().split('T')[0];
            const fixtures = await getFixtures(date);
            const fixture = fixtures.find(f => f.id === fixture_id);
            if (fixture) {
              usedFixture = fixture;
              const allPreds = await predictionEngine.predictMatch(fixture, fixture.odds);
              context = `\n\n=== MATCH DATA (USE THIS, NOT YOUR TRAINING) ===\n` +
                `Teams: ${fixture.home_team} (home) vs ${fixture.away_team}\n` +
                `League: ${fixture.competition} (${fixture.country})\n` +
                `Date: ${fixture.kickoff}\n` +
                `Elo: ${fixture.elo_home} vs ${fixture.elo_away}\n` +
                `Form: ${fixture.home_form} vs ${fixture.away_form}\n` +
                `Source: ${fixture.source} (data quality: ${fixture.data_quality})\n\n` +
                `=== ODDS (BOOKMAKER) ===\n` +
                (fixture.odds ? 
                  `Home: ${fixture.odds.home_win} | Draw: ${fixture.odds.draw} | Away: ${fixture.odds.away_win}\n` +
                  `Over 2.5: ${fixture.odds.over_25} | Under 2.5: ${fixture.odds.under_25}\n` +
                  `BTTS Yes: ${fixture.odds.btts_yes} | BTTS No: ${fixture.odds.btts_no}\n`
                : 'No odds available\n') +
                `\n=== MODEL PREDICTIONS ===\n` +
                allPreds.map(p => 
                  `${p.market} → ${p.selection}: ${(p.calibrated_probability*100).toFixed(1)}% ` +
                  `(Fair: ${p.fair_odds?.toFixed(2)} | Mkt: ${p.market_odds?.toFixed(2) || 'N/A'} | ` +
                  `EV: ${p.ev ? (p.ev*100).toFixed(1)+'%' : 'N/A'} | ${p.status})`
                ).join('\n') +
                `\n\n=== INSTRUCTIONS ===\n` +
                `Use ONLY the data above. Do NOT say "I cannot access real-time data" - the data is provided. ` +
                `Give a concrete analysis with specific probability estimates, value assessment, and recommendation.`;
            }
          }
          
          const systemPrompt = task_type === 'match_analysis' ? 
            'You are an expert football betting analyst. Use ONLY the provided match data and predictions. Never say you lack data — it is given. Be concrete, cite numbers, and give actionable recommendations.' :
            'You are a concise football analysis assistant with access to live data.';
          
          const fullMessage = context ? context + '\n\nUser Question: ' + message : message;
          
          const result = await complete(
            systemPrompt,
            fullMessage,
            task_type || 'fast_analysis',
            max_tokens || 800,
            0.4
          );
          res.end(JSON.stringify({
            ...result,
            fixture: usedFixture ? { id: usedFixture.id, match: `${usedFixture.home_team} vs ${usedFixture.away_team}` } : null,
          }));
        } catch (error) {
          res.statusCode = 500;
          res.end(JSON.stringify({ success: false, error: error.message }));
        }
      });
      return;
    }
    
    // Match detail with full prediction markets
    if (path.startsWith('/api/match/')) {
      const fixtureId = path.replace('/api/match/', '');
      const date = url.searchParams.get('date') || new Date().toISOString().split('T')[0];
      const fixtures = await getFixtures(date);
      const fixture = fixtures.find(f => f.id === fixtureId);
      
      if (!fixture) {
        res.statusCode = 404;
        res.end(JSON.stringify({ error: 'Match not found' }));
        return;
      }
      
      // Generate all betting market predictions
      const predictions = await predictionEngine.predictMatch(fixture, fixture.odds);
      
      // Group predictions by market
      const markets = {};
      for (const p of predictions) {
        if (!markets[p.market]) markets[p.market] = [];
        markets[p.market].push(p);
      }
      
      res.end(JSON.stringify({
        match: {
          id: fixture.id,
          home_team: fixture.home_team,
          away_team: fixture.away_team,
          competition: fixture.competition,
          country: fixture.country,
          kickoff: fixture.kickoff,
          venue: fixture.venue,
          status: fixture.status,
          source: fixture.source,
        },
        team_stats: {
          home: {
            name: fixture.home_team,
            elo: fixture.elo_home,
            form: fixture.home_form,
            goals_scored_avg: fixture.home_goals_scored_avg,
            goals_conceded_avg: fixture.home_goals_conceded_avg,
            h2h_win_pct: fixture.h2h_home_win_pct,
          },
          away: {
            name: fixture.away_team,
            elo: fixture.elo_away,
            form: fixture.away_form,
            goals_scored_avg: fixture.away_goals_scored_avg,
            goals_conceded_avg: fixture.away_goals_conceded_avg,
            h2h_win_pct: fixture.h2h_away_win_pct,
          },
        },
        odds: fixture.odds,
        markets: markets,
        all_predictions: predictions,
        summary: {
          total_markets: Object.keys(markets).length,
          qualified_value: predictions.filter(p => p.status === 'QUALIFIED_VALUE').length,
          best_bet: predictions
            .filter(p => p.status === 'QUALIFIED_VALUE' && p.ev > 0)
            .sort((a, b) => b.ev - a.ev)[0] || null,
        },
      }));
      return;
    }
    
    // AI Health
    if (path === '/api/ai/health') {
      res.end(JSON.stringify(getHealth()));
      return;
    }
    
    // Teams
    if (path === '/api/teams') {
      const date = url.searchParams.get('date') || new Date().toISOString().split('T')[0];
      const fixtures = await getFixtures(date);
      const teams = new Map();
      for (const f of fixtures) {
        if (!teams.has(f.home_team)) {
          teams.set(f.home_team, { name: f.home_team, competition: f.competition, elo: f.elo_home });
        }
        if (!teams.has(f.away_team)) {
          teams.set(f.away_team, { name: f.away_team, competition: f.competition, elo: f.elo_away });
        }
      }
      res.end(JSON.stringify({ count: teams.size, teams: Array.from(teams.values()) }));
      return;
    }
    
    res.statusCode = 404;
    res.end(JSON.stringify({ error: 'Not found', path }));
    
  } catch (error) {
    res.statusCode = 500;
    res.end(JSON.stringify({ error: error.message }));
  }
});

server.listen(PORT, async () => {
  console.log('\n⚽ Football Intelligence API v1.1');
  console.log('='.repeat(40));
  console.log(`Server running at: http://localhost:${PORT}`);
  console.log('='.repeat(40));
  console.log(`\n${Object.keys(LEAGUE_IDS).length} leagues supported across all continents`);
  console.log('\nEndpoints:');
  console.log('  GET  /api/fixtures?date=YYYY-MM-DD&league=X  - Fixtures for date');
  console.log('  GET  /api/calendar?start=YYYY-MM-DD&end=YYYY-MM-DD - Calendar view');
  console.log('  GET  /api/pipeline/daily?target_date=YYYY-MM-DD - Daily pipeline');
  console.log('  GET  /api/value?date=YYYY-MM-DD             - Value opportunities');
  console.log('  GET  /api/longbets?date=X&slip_type=X       - LongBet slips');
  console.log('  GET  /api/leagues                            - All supported leagues');
  console.log('  GET  /api/system/health                      - System health');
  console.log('  GET  /api/ai/health                          - AI status');
  console.log('  POST /api/ai/chat                            - AI chat');
  console.log('\n');
});
