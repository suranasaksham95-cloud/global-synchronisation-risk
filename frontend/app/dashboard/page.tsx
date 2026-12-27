"use client";

import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  Legend,
} from "recharts";
import { apiGet, fmtNum } from "@/lib/api";
import { ErrorState, InfoBanner, KpiCard, LoadingState, PageHeader } from "@/components/UI";

interface OverviewResp {
  kpis: {
    energy_benchmarks: number;
    common_energy_months: number;
    energy_date_start: string;
    energy_date_end: string;
    v1_panel_rows: number;
    v2_validated_comparable_countries: string[];
    best_v1_model: string;
    best_v1_mae: number;
    max_evidence_mae_delta: number;
    china_note: string;
  };
  gsr_definitions: { id: string; name: string; scale: string; description: string }[];
  original_models_summary: { Model: string; MAE: number; RMSE: number; Saved_Evidence_MAE: number }[];
  v2_models_summary: { Model: string; MAE: number; RMSE: number; Test_Observations: number }[];
  key_finding: string;
}

interface SyncResp {
  gsr_series: {
    date: string;
    six_market_gsr: number;
    four_bucket_gsr: number;
    markets_disrupted: number;
  }[];
}

export default function DashboardPage() {
  const [overview, setOverview] = useState<OverviewResp | null>(null);
  const [sync, setSync] = useState<SyncResp | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      apiGet<OverviewResp>("/api/overview"),
      apiGet<SyncResp>("/api/synchronisation?lag=1&scope=train"),
    ])
      .then(([ov, sy]) => {
        setOverview(ov);
        setSync(sy);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load dashboard"));
  }, []);

  if (error) return <ErrorState message={error} />;
  if (!overview || !sync) return <LoadingState />;

  const recentSync = sync.gsr_series.filter((r) => r.date >= "2000-01");

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Global Intelligence Overview"
        title="Global Energy Disruptions & Model Performance"
        description="Live summary of historical energy-shock synchronisation, dataset quality, and reproducible Ridge evaluation results across v1 (IND, JPN, ZAF) and v2 (IND, JPN, USA, ZAF comparable panel)."
      />

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard
          label="Common Monthly Sample"
          value={`${overview.kpis.common_energy_months} mo`}
          sub={`${overview.kpis.energy_date_start} to ${overview.kpis.energy_date_end}`}
        />
        <KpiCard
          label="v1 Core Panel"
          value={`${overview.kpis.v1_panel_rows} rows`}
          sub="IND, JPN, ZAF · 2002–2024"
        />
        <KpiCard
          label="v2 Comparable Countries"
          value={`${overview.kpis.v2_validated_comparable_countries.length} / 5`}
          sub={overview.kpis.v2_validated_comparable_countries.join(", ")}
        />
        <KpiCard
          label="Evidence Match Delta"
          value={fmtNum(overview.kpis.max_evidence_mae_delta, 6)}
          sub="v1 recomputed vs saved CSVs"
        />
      </div>

      <InfoBanner title="Research Summary">{overview.key_finding}</InfoBanner>

      {/* GSR Monthly Series */}
      <div className="gsr-card p-5 sm:p-6">
        <h2 className="text-base font-semibold text-navy-900 mb-1">
          Monthly Global Synchronisation Risk Scores (2000–2026)
        </h2>
        <p className="text-xs text-slate-500 mb-4">
          Comparing Six-Market Monthly GSR against the Four-Bucket Family-Balanced Monthly Score (training-only 95th-percentile thresholds).
        </p>
        <div className="h-80 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={recentSync} margin={{ top: 10, right: 20, left: 0, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} minTickGap={32} />
              <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} unit="%" />
              <Tooltip />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Line type="monotone" dataKey="six_market_gsr" name="Six-Market GSR (%)" stroke="#0f1e36" dot={false} strokeWidth={1.7} />
              <Line type="monotone" dataKey="four_bucket_gsr" name="Four-Bucket GSR (%)" stroke="#0e7490" dot={false} strokeWidth={1.5} strokeDasharray="4 4" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Model Comparisons v1 vs v2 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="gsr-card p-5 sm:p-6">
          <h2 className="text-base font-semibold text-navy-900 mb-1">
            v1 Original Study — Overall Holdout MAE (n = 42)
          </h2>
          <p className="text-xs text-slate-500 mb-4">IND, JPN, ZAF · Train 2002–2017 · Test 2018–2024</p>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={overview.original_models_summary} margin={{ top: 12, right: 16, left: 0, bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                <XAxis dataKey="Model" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="MAE" name="MAE (pp)" fill="#0f1e36" radius={[4, 4, 0, 0]} />
                <Bar dataKey="RMSE" name="RMSE (pp)" fill="#0e7490" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="gsr-card p-5 sm:p-6">
          <h2 className="text-base font-semibold text-navy-900 mb-1">
            v2 Expanded Panel — Overall Holdout MAE (n = 56)
          </h2>
          <p className="text-xs text-slate-500 mb-4">IND, JPN, USA, ZAF · CHN Mfg unavailable in WDI</p>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={overview.v2_models_summary} margin={{ top: 12, right: 16, left: 0, bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                <XAxis dataKey="Model" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="MAE" name="MAE (pp)" fill="#0e7490" radius={[4, 4, 0, 0]} />
                <Bar dataKey="RMSE" name="RMSE (pp)" fill="#b45309" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Three GSR Definitions */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {overview.gsr_definitions.map((d) => (
          <div key={d.id} className="gsr-card p-5">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-tealaccent-600">{d.scale}</div>
            <div className="font-semibold text-sm text-navy-900 mt-1">{d.name}</div>
            <p className="text-xs text-slate-600 mt-2 leading-relaxed">{d.description}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
