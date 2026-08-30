"use client";

import { useState, useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { fixturesApi, pipelineApi } from "@/lib/api";
import { format, addDays } from "date-fns";
import Link from "next/link";
import { Search, Filter, RefreshCw, Calendar, ChevronRight } from "lucide-react";

export default function FixturesPage() {
  const [selectedDate, setSelectedDate] = useState(format(new Date(), "yyyy-MM-dd"));
  const [search, setSearch] = useState("");
  const [league, setLeague] = useState<string>("");
  const [refreshing, setRefreshing] = useState(false);

  const { data, isLoading, refetch } = useQuery({
    queryKey: ["fixtures", selectedDate],
    queryFn: () => fixturesApi.getAll(selectedDate),
  });

  const { data: daily } = useQuery({
    queryKey: ["daily", selectedDate],
    queryFn: () => pipelineApi.getDaily(selectedDate),
  });

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      await refetch();
    } finally {
      setRefreshing(false);
    }
  };

  const fixtures = data?.fixtures || [];
  const leagues = useMemo(() => Array.from(new Set(fixtures.map((f) => f.competition))).sort(), [fixtures]);
  const filtered = useMemo(() => {
    return fixtures.filter((f) => {
      if (league && f.competition !== league) return false;
      if (search) {
        const s = search.toLowerCase();
        return f.home_team.toLowerCase().includes(s) || f.away_team.toLowerCase().includes(s);
      }
      return true;
    });
  }, [fixtures, league, search]);

  const today = format(new Date(), "yyyy-MM-dd");
  const dateOptions = Array.from({ length: 7 }, (_, i) => {
    const d = addDays(new Date(), i);
    return { value: format(d, "yyyy-MM-dd"), label: format(d, "EEE, MMM d") };
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight flex items-center gap-3">
          <Calendar className="w-8 h-8 text-primary" />
          Fixtures
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          {filtered.length} of {fixtures.length} matches on {format(new Date(selectedDate), "EEEE, MMMM d, yyyy")}
        </p>
      </div>

      {/* Date selector */}
      <div className="flex flex-wrap gap-2">
        {dateOptions.map((d) => (
          <button
            key={d.value}
            onClick={() => setSelectedDate(d.value)}
            className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
              selectedDate === d.value
                ? "bg-primary text-primary-foreground"
                : "bg-card border border-border text-muted-foreground hover:text-foreground"
            }`}
          >
            {d.label}
          </button>
        ))}
        <button
          onClick={handleRefresh}
          disabled={refreshing}
          className="ml-auto flex items-center gap-2 px-3 py-1.5 rounded-md bg-card border border-border text-sm hover:text-foreground"
        >
          <RefreshCw className={`w-4 h-4 ${refreshing ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {/* Filters */}
      <div className="flex flex-col md:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search team..."
            className="w-full pl-10 pr-3 py-2 rounded-md bg-card border border-border text-sm focus:outline-none focus:border-primary"
          />
        </div>
        <select
          value={league}
          onChange={(e) => setLeague(e.target.value)}
          className="px-3 py-2 rounded-md bg-card border border-border text-sm focus:outline-none focus:border-primary"
        >
          <option value="">All Leagues</option>
          {leagues.map((l) => (
            <option key={l} value={l}>
              {l}
            </option>
          ))}
        </select>
      </div>

      {/* Fixtures list */}
      {isLoading ? (
        <div className="space-y-2">
          {[...Array(8)].map((_, i) => (
            <div key={i} className="h-20 rounded-lg bg-card animate-pulse" />
          ))}
        </div>
      ) : filtered.length === 0 ? (
        <div className="p-12 rounded-lg bg-card border border-border text-center">
          <p className="text-muted-foreground">No fixtures found</p>
          <p className="text-sm text-muted-foreground mt-2">Try a different date or clear filters</p>
        </div>
      ) : (
        <div className="space-y-2">
          {filtered.map((f) => {
            const matchPrediction = daily?.top_signals?.find((s) => s.fixture_id === f.id);
            return (
              <Link
                key={f.id}
                href={`/fixtures/${f.id}`}
                className="block p-4 rounded-lg bg-card border border-border hover:border-primary/40 transition-all group"
              >
                <div className="flex items-center justify-between gap-4">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 text-[10px] text-muted-foreground font-mono uppercase tracking-wider mb-1.5">
                      <span>{f.competition}</span>
                      {f.venue && (
                        <>
                          <span>•</span>
                          <span>{f.venue}</span>
                        </>
                      )}
                      {f.source && f.source !== "mock_source" && (
                        <>
                          <span>•</span>
                          <span className="text-emerald-400">{f.source}</span>
                        </>
                      )}
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="font-medium flex-1 text-right">{f.home_team}</span>
                      <span className="text-xs text-muted-foreground font-mono">vs</span>
                      <span className="font-medium flex-1">{f.away_team}</span>
                    </div>
                    <div className="flex items-center gap-3 mt-1.5 text-[10px] text-muted-foreground font-mono">
                      <span>Form: {f.home_form || "—"} / {f.away_form || "—"}</span>
                      <span>•</span>
                      <span>GPG: {f.home_goals_scored_avg?.toFixed(2)} / {f.away_goals_scored_avg?.toFixed(2)}</span>
                    </div>
                  </div>
                  <div className="text-right flex-shrink-0 flex items-center gap-3">
                    {matchPrediction && (
                      <div className="text-right">
                        <div className="text-[10px] text-muted-foreground uppercase">{matchPrediction.market.replace(/_/g, " ")}</div>
                        <div className="text-sm font-bold text-emerald-400">
                          {matchPrediction.probability.toFixed(0)}%
                        </div>
                      </div>
                    )}
                    <div className="text-right">
                      <div className="text-sm font-mono">{f.kickoff && format(new Date(f.kickoff), "HH:mm")}</div>
                      <div className="text-[10px] text-muted-foreground">{f.kickoff && format(new Date(f.kickoff), "MMM d")}</div>
                    </div>
                    <ChevronRight className="w-5 h-5 text-muted-foreground group-hover:text-primary" />
                  </div>
                </div>
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}
