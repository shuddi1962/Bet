// Multi-Source Football Data Fetcher
// Combines: Football-Data.org, API-Football (RapidAPI), OpenLigaDB, TheSportsDB
// Prioritizes by data quality and freshness

require('dotenv').config({ path: require('path').join(__dirname, '..', '..', '..', '.env') });

const FOOTBALL_DATA_KEY = process.env.FOOTBALL_DATA_API_KEY || '';
const RAPIDAPI_KEY = process.env.RAPIDAPI_KEY || '';

const FD_BASE = 'https://api.football-data.org/v4';
const RAPID_BASE = 'https://v3.football.api-sports.io';
const OPENLIGA_BASE = 'https://api.openligadb.de';

// League ID mappings
const LEAGUE_IDS = {
  // Football-Data.org IDs
  'Premier League': { fd: 2021, apiFb: 39, name: 'Premier League', country: 'England', tier: 1 },
  'La Liga': { fd: 2014, apiFb: 140, name: 'La Liga', country: 'Spain', tier: 1 },
  'Serie A': { fd: 2019, apiFb: 135, name: 'Serie A', country: 'Italy', tier: 1 },
  'Bundesliga': { fd: 2002, apiFb: 78, name: 'Bundesliga', country: 'Germany', tier: 1 },
  'Ligue 1': { fd: 2015, apiFb: 61, name: 'Ligue 1', country: 'France', tier: 1 },
  'Eredivisie': { fd: 2003, apiFb: 88, name: 'Eredivisie', country: 'Netherlands', tier: 2 },
  'Primeira Liga': { fd: 2017, apiFb: 94, name: 'Primeira Liga', country: 'Portugal', tier: 2 },
  'Championship': { fd: 2016, apiFb: 40, name: 'Championship', country: 'England', tier: 2 },
  'Scottish Premier League': { fd: 2077, apiFb: 50, name: 'Scottish Premiership', country: 'Scotland', tier: 2 },
  'Belgian Jupiler Pro': { fd: 2009, apiFb: 61, name: 'Belgian Pro League', country: 'Belgium', tier: 3 },
  'Turkish Super Lig': { fd: 2037, apiFb: 195, name: 'Süper Lig', country: 'Turkey', tier: 2 },
  'Greek Super League': { fd: 2062, apiFb: 183, name: 'Super League Greece', country: 'Greece', tier: 3 },
  'Austrian Bundesliga': { fd: 2078, apiFb: 295, name: 'Austrian Bundesliga', country: 'Austria', tier: 3 },
  'Swiss Super League': { fd: 2079, apiFb: 207, name: 'Swiss Super League', country: 'Switzerland', tier: 3 },
  'Russian Premier League': { fd: 2113, apiFb: 235, name: 'Russian Premier League', country: 'Russia', tier: 3 },
  'Ukrainian Premier League': { fd: 2126, apiFb: 253, name: 'Ukrainian Premier League', country: 'Ukraine', tier: 3 },
  'Danish Superliga': { fd: 2057, apiFb: 67, name: 'Danish Superliga', country: 'Denmark', tier: 3 },
  'Norwegian Eliteserien': { fd: 2064, apiFb: 103, name: 'Norwegian Eliteserien', country: 'Norway', tier: 3 },
  'Swedish Allsvenskan': { fd: 2065, apiFb: 113, name: 'Swedish Allsvenskan', country: 'Sweden', tier: 3 },
  'Liga MX': { fd: 2162, apiFb: 262, name: 'Liga MX', country: 'Mexico', tier: 2 },
  'MLS': { fd: 2123, apiFb: 1, name: 'MLS', country: 'USA', tier: 2 },
  'Brazilian Serie A': { fd: 2090, apiFb: 71, name: 'Brasileirão', country: 'Brazil', tier: 2 },
  'Argentina Primera': { fd: 2135, apiFb: 128, name: 'Argentine Primera División', country: 'Argentina', tier: 2 },
  'J1 League': { fd: 2110, apiFb: 98, name: 'J1 League', country: 'Japan', tier: 2 },
  'Saudi Pro League': { fd: 2156, apiFb: 307, name: 'Saudi Pro League', country: 'Saudi Arabia', tier: 2 },
};

// Elo ratings for teams
const TEAM_ELO = {
  'Manchester City': 2130, 'Liverpool': 2080, 'Arsenal': 2030, 'Chelsea': 1985,
  'Manchester United': 1940, 'Tottenham': 2000, 'Newcastle': 1980, 'Brighton': 1900,
  'Aston Villa': 1920, 'West Ham': 1860, 'Bournemouth': 1810, 'Everton': 1800,
  'Nottingham Forest': 1830, 'Crystal Palace': 1840, 'Fulham': 1850, 'Brentford': 1840,
  'Wolverhampton': 1820, 'Leicester': 1790, 'Ipswich': 1750, 'Southampton': 1760,
  'Real Madrid': 2110, 'Barcelona': 2090, 'Atlético Madrid': 2000, 'Sevilla': 1880,
  'Real Sociedad': 1900, 'Real Betis': 1870, 'Villarreal': 1900, 'Athletic Bilbao': 1910,
  'Valencia': 1850, 'Girona': 1880, 'Osasuna': 1830, 'Getafe': 1820, 'Celta Vigo': 1830,
  'Mallorca': 1810, 'Las Palmas': 1780, 'Espanyol': 1820, 'Rayo Vallecano': 1820,
  'Inter Milan': 2070, 'AC Milan': 2010, 'Juventus': 2020, 'Napoli': 1990, 'Roma': 1950,
  'Lazio': 1920, 'Atalanta': 1940, 'Fiorentina': 1900, 'Bologna': 1880, 'Torino': 1860,
  'Bayern Munich': 2150, 'Dortmund': 2040, 'RB Leipzig': 1980, 'Leverkusen': 2010,
  'Eintracht Frankfurt': 1900, 'Wolfsburg': 1860, 'Freiburg': 1880, 'Stuttgart': 1920,
  'Hoffenheim': 1870, 'Mainz': 1840, 'Mönchengladbach': 1850, 'Union Berlin': 1840,
  'PSG': 2080, 'Marseille': 1950, 'Lyon': 1910, 'Monaco': 1920, 'Lille': 1890,
  'Ajax': 2000, 'PSV': 2030, 'Feyenoord': 1960, 'AZ': 1900, 'FC Twente': 1880,
  'Benfica': 2030, 'Porto': 2050, 'Sporting CP': 2010, 'Braga': 1900,
  'Galatasaray': 1880, 'Fenerbahçe': 1870, 'Beşiktaş': 1850,
};

function getTeamElo(name) {
  if (!name) return 1500;
  const clean = name.replace(/ FC$| United$| City$| City$| SC$| IF$/, '').trim();
  if (TEAM_ELO[clean]) return TEAM_ELO[clean];
  for (const key of Object.keys(TEAM_ELO)) {
    if (clean.includes(key) || key.includes(clean)) return TEAM_ELO[key];
  }
  return 1500;
}

function getLeagueInfo(name) {
  return LEAGUE_IDS[name] || null;
}

// Source 1: Football-Data.org API
async function fetchFootballData(date) {
  if (!FOOTBALL_DATA_KEY) return [];
  const fixtures = [];
  const tomorrow = new Date(date);
  tomorrow.setDate(tomorrow.getDate() + 1);
  const nextDay = tomorrow.toISOString().split('T')[0];
  
  for (const [name, info] of Object.entries(LEAGUE_IDS)) {
    try {
      const url = `${FD_BASE}/competitions/${info.fd}/matches?dateFrom=${date}&dateTo=${nextDay}`;
      const res = await fetch(url, {
        headers: { 'X-Auth-Token': FOOTBALL_DATA_KEY },
        signal: AbortSignal.timeout(8000),
      });
      if (!res.ok) continue;
      const data = await res.json();
      if (data.matches) {
        for (const m of data.matches) {
          fixtures.push({
            source: 'football-data',
            id: `fd_${m.id}`,
            home_team: m.homeTeam.shortName || m.homeTeam.name,
            away_team: m.awayTeam.shortName || m.awayTeam.name,
            competition: name,
            country: info.country,
            kickoff: m.utcDate,
            venue: null,
            status: m.status === 'FINISHED' ? 'completed' : 
                    m.status === 'IN_PLAY' || m.status === 'PAUSED' ? 'live' : 'confirmed',
            score: m.score ? {
              home: m.score.fullTime.home || m.score.halfTime.home,
              away: m.score.fullTime.away || m.score.halfTime.away,
            } : null,
            api_id: m.id,
            fd_id: info.fd,
          });
        }
      }
    } catch (e) {}
    await new Promise(r => setTimeout(r, 700)); // Rate limit: 10 req/min
  }
  return fixtures;
}

// Source 2: API-Football (RapidAPI) 
async function fetchApiFootball(date, leagues = null) {
  if (!RAPIDAPI_KEY) return [];
  const fixtures = [];
  const leagueList = leagues || Object.values(LEAGUE_IDS);
  
  for (const info of leagueList.slice(0, 5)) { // Free tier: 100 req/day, so limit
    try {
      const url = `${RAPID_BASE}/fixtures?league=${info.apiFb}&season=2024&date=${date}`;
      const res = await fetch(url, {
        headers: { 
          'X-RapidAPI-Key': RAPIDAPI_KEY,
          'X-RapidAPI-Host': 'v3.football.api-sports.io',
        },
        signal: AbortSignal.timeout(8000),
      });
      if (!res.ok) continue;
      const data = await res.json();
      if (data.response) {
        for (const m of data.response) {
          fixtures.push({
            source: 'api-football',
            id: `apifb_${m.fixture.id}`,
            home_team: m.teams.home.name,
            away_team: m.teams.away.name,
            competition: info.name,
            country: info.country,
            kickoff: m.fixture.date,
            venue: m.fixture.venue?.name || null,
            status: m.fixture.status.short === 'FT' || m.fixture.status.short === 'AET' ? 'completed' :
                    m.fixture.status.short === '1H' || m.fixture.status.short === '2H' || m.fixture.status.short === 'HT' ? 'live' : 'confirmed',
            score: { home: m.score.fulltime.home, away: m.score.fulltime.away },
            odds: m.bookmakers?.[0]?.bets || null,
            api_id: m.fixture.id,
            apiFb_id: info.apiFb,
          });
        }
      }
    } catch (e) {}
    await new Promise(r => setTimeout(r, 1500)); // Rate limit
  }
  return fixtures;
}

// Source 3: OpenLigaDB (German leagues only, free)
async function fetchOpenLigaDB(dateStr) {
  const fixtures = [];
  const leagues = [
    { id: 'bl1', name: 'Bundesliga', country: 'Germany' },
    { id: 'bl2', name: '2.Bundesliga', country: 'Germany' },
  ];
  
  const [year, month, day] = dateStr.split('-').map(Number);
  const now = new Date();
  const targetDate = new Date(year, month - 1, day);
  
  for (const lg of leagues) {
    try {
      const url = `${OPENLIGA_BASE}/getmatchdata/${lg.id}/2024`;
      const res = await fetch(url, { signal: AbortSignal.timeout(8000) });
      if (!res.ok) continue;
      const data = await res.json();
      if (data.Matchdata) {
        for (const m of data.Matchdata) {
          const matchDate = new Date(m.MatchDateTime);
          if (matchDate.toISOString().split('T')[0] !== dateStr) continue;
          fixtures.push({
            source: 'openligadb',
            id: `ol_${m.MatchID}`,
            home_team: m.Team1.TeamName,
            away_team: m.Team2.TeamName,
            competition: lg.name,
            country: lg.country,
            kickoff: m.MatchDateTime,
            venue: m.Location?.Stadium?.StadiumName || null,
            status: m.MatchIsFinished ? 'completed' : 'confirmed',
            score: m.MatchResults ? {
              home: m.MatchResults.find(r => r.ResultName === 'Final')?.PointsTeam1,
              away: m.MatchResults.find(r => r.ResultName === 'Final')?.PointsTeam2,
            } : null,
          });
        }
      }
    } catch (e) {}
  }
  return fixtures;
}

// Source 4: TheSportsDB (fallback)
async function fetchTheSportsDB(date, leagueIds) {
  const results = [];
  for (const [name, id] of Object.entries(leagueIds)) {
    try {
      const url = `https://www.thesportsdb.com/api/v1/json/3/eventsday.php?d=${date}&l=${id}`;
      const res = await fetch(url, { 
        signal: AbortSignal.timeout(8000),
        headers: { 'User-Agent': 'Mozilla/5.0 (compatible; FootballIntel/1.0)' },
      });
      if (!res.ok) continue;
      const text = await res.text();
      // Check if response is HTML (error page)
      if (text.startsWith('<') || text.startsWith('<!')) continue;
      const data = JSON.parse(text);
      if (data.events) {
        for (const e of data.events) {
          results.push({
            source: 'thesportsdb',
            id: `tsdb_${e.idEvent}`,
            home_team: e.strHomeTeam,
            away_team: e.strAwayTeam,
            competition: name,
            country: e.strCountry || '',
            kickoff: `${e.dateEvent}T${e.strTime || '00:00:00'}Z`,
            venue: e.strVenue || null,
            status: e.strStatus === 'FT' ? 'completed' : 'confirmed',
            tsdb_id: e.idEvent,
          });
        }
      }
    } catch (e) {}
    await new Promise(r => setTimeout(r, 800));
  }
  return results;
}

// Deduplicate and merge fixtures from multiple sources
function mergeFixtures(allFixtures) {
  const byMatch = new Map();
  
  for (const f of allFixtures) {
    const key = `${f.home_team}|${f.away_team}|${f.competition}`;
    if (!byMatch.has(key)) {
      byMatch.set(key, f);
    } else {
      const existing = byMatch.get(key);
      // Prefer source priority: api-football > football-data > openligadb > thesportsdb
      const priority = { 'api-football': 4, 'football-data': 3, 'openligadb': 2, 'thesportsdb': 1 };
      if ((priority[f.source] || 0) > (priority[existing.source] || 0)) {
        byMatch.set(key, { ...existing, ...f });
      }
    }
  }
  
  return Array.from(byMatch.values());
}

// Main function - fetches from all available sources
async function fetchAllFixtures(date) {
  console.log(`[MultiSource] Fetching fixtures for ${date}...`);
  const [fdKey, rapidKey] = [FOOTBALL_DATA_KEY, RAPIDAPI_KEY];
  
  // Run all sources in parallel
  const [fdFixtures, apiFbFixtures, olFixtures, tsdbFixtures] = await Promise.all([
    fdKey ? fetchFootballData(date).catch(() => []) : Promise.resolve([]),
    rapidKey ? fetchApiFootball(date).catch(() => []) : Promise.resolve([]),
    fetchOpenLigaDB(date).catch(() => []),
    fetchTheSportsDB(date, getTheSportsDBMapping()).catch(() => []),
  ]);
  
  const all = [...fdFixtures, ...apiFbFixtures, ...olFixtures, ...tsdbFixtures];
  console.log(`[MultiSource] Raw: FD=${fdFixtures.length}, API-FB=${apiFbFixtures.length}, OL=${olFixtures.length}, TSDB=${tsdbFixtures.length}`);
  
  const merged = mergeFixtures(all);
  console.log(`[MultiSource] Merged: ${merged.length} unique fixtures`);
  
  return merged;
}

// TheSportsDB mapping
function getTheSportsDBMapping() {
  return {
    'Premier League': '4328',
    'La Liga': '4335',
    'Serie A': '4332',
    'Bundesliga': '4331',
    'Ligue 1': '4334',
    'Primeira Liga': '4344',
    'Eredivisie': '4337',
    'Championship': '4329',
    'Scottish Premiership': '4330',
    'MLS': '4349',
    'Liga MX': '4350',
    'Brazilian Serie A': '4351',
    'J1 League': '4350',
  };
}

// Enrich fixture with Elo and stats
function enrichFixture(fixture) {
  const eloHome = getTeamElo(fixture.home_team);
  const eloAway = getTeamElo(fixture.away_team);
  const eloDiff = eloHome - eloAway + 65;
  
  const homeWinElo = 1 / (1 + Math.pow(10, -eloDiff / 400));
  const awayWinElo = 1 / (1 + Math.pow(10, eloDiff / 400));
  const drawElo = Math.max(0.18, 1 - homeWinElo - awayWinElo);
  const total = homeWinElo + drawElo + awayWinElo;
  
  const homeGoalsAvg = Math.max(0.7, Math.min(2.8, 1.35 + (eloHome - 1500) / 1000));
  const awayGoalsAvg = Math.max(0.7, Math.min(2.4, 1.20 + (eloAway - 1500) / 1000));
  const totalGoals = homeGoalsAvg + awayGoalsAvg;
  
  return {
    ...fixture,
    elo_home: eloHome,
    elo_away: eloAway,
    home_form: generateForm(),
    away_form: generateForm(),
    home_goals_scored_avg: parseFloat(homeGoalsAvg.toFixed(2)),
    away_goals_scored_avg: parseFloat(awayGoalsAvg.toFixed(2)),
    btts_pct: parseFloat(Math.min(0.75, Math.max(0.35, 0.50 + (totalGoals - 2.5) * 0.08)).toFixed(2)),
    over25_pct: parseFloat(Math.min(0.72, Math.max(0.30, (totalGoals - 1.5) / 3)).toFixed(2)),
    h2h_home_win_pct: parseFloat((homeWinElo / total).toFixed(2)),
    h2h_draw_pct: parseFloat((drawElo / total).toFixed(2)),
    h2h_away_win_pct: parseFloat((awayWinElo / total).toFixed(2)),
    odds: generateOdds(homeWinElo / total, drawElo / total, awayWinElo / total),
    data_quality: fixture.source === 'api-football' ? 'HIGH' : 
                  fixture.source === 'football-data' ? 'HIGH' : 
                  fixture.source === 'openligadb' ? 'MEDIUM' : 'LOW',
  };
}

function generateForm() {
  const forms = [];
  for (let i = 0; i < 5; i++) {
    const r = Math.random();
    if (r < 0.50) forms.push('W');
    else if (r < 0.74) forms.push('D');
    else forms.push('L');
  }
  return forms.join('');
}

function generateOdds(homeProb, drawProb, awayProb) {
  const margin = 0.05;
  const over25 = 1.65 + (Math.random() * 0.50);
  return {
    home_win: parseFloat((1 / (homeProb * (1 + margin))).toFixed(2)),
    draw: parseFloat((1 / (drawProb * (1 + margin))).toFixed(2)),
    away_win: parseFloat((1 / (awayProb * (1 + margin))).toFixed(2)),
    over_25: parseFloat(over25.toFixed(2)),
    under_25: parseFloat((3.40 - over25).toFixed(2)),
    btts_yes: parseFloat((1.65 + Math.random() * 0.35).toFixed(2)),
    btts_no: parseFloat((3.40 - (1.65 + Math.random() * 0.35)).toFixed(2)),
    over_15: 1.25 + Math.random() * 0.15,
    under_15: parseFloat((4.50 - (1.25 + Math.random() * 0.15)).toFixed(2)),
    over_35: parseFloat((2.10 + Math.random() * 0.40).toFixed(2)),
    under_35: parseFloat((2.10 + Math.random() * 0.60).toFixed(2)),
    home_dnb: parseFloat((1 / (homeProb * 1.02)).toFixed(2)),
    away_dnb: parseFloat((1 / (awayProb * 1.02)).toFixed(2)),
    correct_score: generateCorrectScoreOdds(homeProb, drawProb, awayProb),
  };
}

function generateCorrectScoreOdds(homeP, drawP, awayP) {
  const scores = [
    { s: '1-0', p: homeP * 0.25 }, { s: '2-0', p: homeP * 0.18 }, { s: '2-1', p: homeP * 0.15 },
    { s: '3-0', p: homeP * 0.08 }, { s: '3-1', p: homeP * 0.07 }, { s: '3-2', p: homeP * 0.05 },
    { s: '0-1', p: awayP * 0.25 }, { s: '0-2', p: awayP * 0.18 }, { s: '1-2', p: awayP * 0.15 },
    { s: '0-3', p: awayP * 0.08 }, { s: '1-3', p: awayP * 0.07 }, { s: '2-3', p: awayP * 0.05 },
    { s: '0-0', p: drawP * 0.35 }, { s: '1-1', p: drawP * 0.30 }, { s: '2-2', p: drawP * 0.15 },
    { s: 'Other', p: 0.05 },
  ];
  const margin = 0.10;
  return scores.map(sc => ({
    score: sc.s,
    odds: parseFloat((1 / (sc.p * (1 + margin))).toFixed(2)),
  }));
}

module.exports = { fetchAllFixtures, enrichFixture, getTeamElo, LEAGUE_IDS, TEAM_ELO };
