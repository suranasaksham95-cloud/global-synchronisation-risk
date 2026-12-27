"use client";

import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiGet, fmtNum } from "@/lib/api";
import { CautionBanner, ErrorState, LoadingState, PageHeader } from "@/components/UI";

interface SyncData {
  caution: string;
  shock_distribution: { Number_of_Markets_in_Disruption: number; Months: number }[];
  jaccard_labels: string[];
  jaccard_matrix: Record<string, string | number>[];
  lead_lag_pairs: {
    Source_Market: string;
    Target_Market: string;
    Lag_Months: number;
    Observations: number;
    Pearson_r: number;
    Spearman_rho: number;
  }[];
}

function heatColor(v: number): string {
  if (v >= 0.99) return "#0f1e36";
  if (v >= 0.35) return "#0e7490";
  if (v >= 0.2) return "#38bdf8";
  if (v >= 0.1) return "#bae6fd";
  return "#f1f5f9";
}

export default function SynchronisationPage() {
  const [data, setData] = useState<SyncData | null>(null);
  const [lag, setLag] = useState(1);
  const [scope, setScope] = useState<"train" | "full">("train");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setError(null);
    apiGet<SyncData>(`/api/synchronisation?lag=${lag}&scope=${scope}`)
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load synchronisation data"));
  }, [lag, scope]);

  if (error) return <ErrorState message={error} />;
  if (!data) return <LoadingState />;

  const leadLagChart = data.lead_lag_pairs.slice(0, 10).map((r) => ({
    pair: `${r.Source_Market} → ${r.Target_Market}`,
    pearson: r.Pearson_r,
    spearman: r.Spearman_rho,
  }));

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Synchronisation Intelligence"
        title="Cross-Market Shock Co-occurrence & Lagged Associations"
        description="Examine how often disruptions occur simultaneously across oil, natural gas, coal, and LNG benchmarks — plus pairwise Jaccard similarity and lagged correlations."
      />

      <CautionBanner title="Association ≠ Causation">{data.caution}</CautionBanner>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="gsr-card p-5 sm:p-6">
          <h2 className="text-base font-semibold text-navy-900 mb-3">
            Simultaneous Shock-Count Distribution (Monthly)
          </h2>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.shock_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                <XAxis dataKey="Number_of_Markets_in_Disruption" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="Months" fill="#0e7490" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="gsr-card p-5 sm:p-6 overflow-x-auto">
          <h2 className="text-base font-semibold text-navy-900 mb-3">
            Pairwise Shock Similarity Matrix (Jaccard Index)
          </h2>
          <table className="w-full text-xs border-collapse">
            <thead>
              <tr>
                <th className="p-2 text-left text-slate-500">Market</th>
                {data.jaccard_labels.map((l) => (
                  <th key={l} className="p-1.5 text-center text-slate-500 font-medium">
                    {l.split(" ")[0]}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.jaccard_matrix.map((row) => (
                <tr key={String(row.market)}>
                  <td className="p-2 font-medium text-navy-900 whitespace-nowrap">{String(row.market)}</td>
                  {data.jaccard_labels.map((l) => {
                    const v = Number(row[l] ?? 0);
                    return (
                      <td
                        key={l}
                        className="p-2 text-center font-mono rounded-sm border border-white"
                        style={{
                          backgroundColor: heatColor(v),
                          color: v >= 0.35 ? "#ffffff" : "#0f1e36",
                        }}
                      >
                        {fmtNum(v, 3)}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Lead-lag controls & chart */}
      <div className="gsr-card p-5 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
          <div>
            <h2 className="text-base font-semibold text-navy-900">
              Cross-Market Lagged Associations (Source at t − {lag} → Target at t)
            </h2>
            <p className="text-xs text-slate-500">Select lag and sample scope (training-only recommended for leakage safety).</p>
          </div>
          <div className="flex flex-wrap items-center gap-3 text-xs">
            <select
              value={scope}
              onChange={(e) => setScope(e.target.value as "train" | "full")}
              className="border border-slate-300 rounded-md px-2.5 py-1.5 bg-white font-medium"
            >
              <option value="train">Training Split Only</option>
              <option value="full">Full Common Sample</option>
            </select>
            <select
              value={lag}
              onChange={(e) => setLag(Number(e.target.value))}
              className="border border-slate-300 rounded-md px-2.5 py-1.5 bg-white font-medium"
            >
              <option value={0}>Lag 0 (Same month)</option>
              <option value={1}>Lag 1 month</option>
              <option value={2}>Lag 2 months</option>
              <option value={3}>Lag 3 months</option>
            </select>
          </div>
        </div>
        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={leadLagChart} layout="vertical" margin={{ left: 130, right: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis type="number" domain={[-0.4, 0.7]} tick={{ fontSize: 11 }} />
              <YAxis type="category" dataKey="pair" tick={{ fontSize: 10 }} width={130} />
              <Tooltip />
              <Bar dataKey="pearson" name="Pearson r" radius={[0, 4, 4, 0]}>
                {leadLagChart.map((d, i) => (
                  <Cell key={i} fill={d.pearson >= 0 ? "#0e7490" : "#be123c"} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
