"use client";

import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiGet, fmtNum } from "@/lib/api";
import { ErrorState, InfoBanner, LoadingState, PageHeader } from "@/components/UI";

interface VerificationResp {
  mode: string;
  summary: { Model: string; MAE: number; RMSE: number; Mean_Error: number; Backtest_Observations?: number; Test_Observations?: number }[];
  metrics_filtered: { n: number; MAE: number | null; RMSE: number | null; Mean_Error: number | null; R2: number | null };
  records: {
    Country: string;
    Year: number;
    Sector: string;
    Model: string;
    Actual_Growth: number;
    Predicted_Growth: number;
    Error?: number;
    Absolute_Error: number;
  }[];
}

export default function VerificationPage() {
  const [mode, setMode] = useState("holdout_2018_2024");
  const [sector, setSector] = useState("ALL");
  const [model, setModel] = useState("Baseline");
  const [data, setData] = useState<VerificationResp | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setError(null);
    apiGet<VerificationResp>(
      `/api/historical-verification?mode=${mode}&sector=${sector}&model=${model}`
    )
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load verification data"));
  }, [mode, sector, model]);

  if (error) return <ErrorState message={error} />;
  if (!data) return <LoadingState />;

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Historical Verification"
        title="Chronological Out-of-Sample Backtesting & Audit"
        description="Compare actual sector growth against historical out-of-sample predictions across fixed 2018–2024 holdout, expanding-window (2013–2024), rolling 10-year (2012–2024), and v2 expanded holdouts."
      />

      <InfoBanner title="Zero Leakage Split">
        All chronological evaluations enforce strictly lagged inputs (year t−1) and fit imputers, scalers, and Ridge coefficients on prior years only. Baseline outperforms more complex synchronisation specifications across every validation window.
      </InfoBanner>

      {/* Filters */}
      <div className="gsr-card p-4 grid grid-cols-1 sm:grid-cols-3 gap-3.5">
        <div>
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
            Evaluation Scheme
          </label>
          <select
            value={mode}
            onChange={(e) => setMode(e.target.value)}
            className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm bg-white"
          >
            <option value="holdout_2018_2024">v1 Fixed Holdout (2018–2024, n=42)</option>
            <option value="expanding_backtest_2013_2024">Expanding-Window Backtest (2013–2024, n=72)</option>
            <option value="rolling_backtest_2012_2024">Rolling 10-Yr Backtest (2012–2024, n=78)</option>
            <option value="v2_holdout_2018_2024">v2 Expanded Holdout (IND/JPN/USA/ZAF, n=56)</option>
          </select>
        </div>
        <div>
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
            Sector Filter
          </label>
          <select
            value={sector}
            onChange={(e) => setSector(e.target.value)}
            className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm bg-white"
          >
            <option value="ALL">All Validated Sectors</option>
            <option value="Agriculture">Agriculture</option>
            <option value="Manufacturing">Manufacturing</option>
          </select>
        </div>
        <div>
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
            Inspect Model Rows
          </label>
          <select
            value={model}
            onChange={(e) => setModel(e.target.value)}
            className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm bg-white"
          >
            <option value="Baseline">Baseline</option>
            <option value="Exposure_Aware">Exposure_Aware</option>
            <option value="Synchronisation_Aware">Synchronisation_Aware</option>
            <option value="Family_Aware">Family_Aware</option>
            <option value="ALL">All Models</option>
          </select>
        </div>
      </div>

      {/* Summary Chart */}
      <div className="gsr-card p-5 sm:p-6">
        <h2 className="text-base font-semibold text-navy-900 mb-3">
          Model Comparison Summary ({mode.replaceAll("_", " ")})
        </h2>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data.summary}>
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

      {/* Filtered Records Table */}
      <div className="gsr-card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-semibold text-navy-900">
            Evaluated Observations (n = {data.metrics_filtered.n} · MAE {fmtNum(data.metrics_filtered.MAE, 3)} pp · RMSE {fmtNum(data.metrics_filtered.RMSE, 3)} pp)
          </h2>
        </div>
        <div className="overflow-x-auto max-h-96">
          <table className="w-full">
            <thead>
              <tr>
                <th className="gsr-table-th">Country</th>
                <th className="gsr-table-th">Year</th>
                <th className="gsr-table-th">Sector</th>
                <th className="gsr-table-th">Model</th>
                <th className="gsr-table-th">Actual (%)</th>
                <th className="gsr-table-th">Predicted (%)</th>
                <th className="gsr-table-th">Abs Error</th>
              </tr>
            </thead>
            <tbody>
              {data.records.slice(0, 100).map((r, i) => (
                <tr key={i}>
                  <td className="gsr-table-td font-medium">{r.Country}</td>
                  <td className="gsr-table-td">{r.Year}</td>
                  <td className="gsr-table-td">{r.Sector}</td>
                  <td className="gsr-table-td font-mono text-xs">{r.Model}</td>
                  <td className="gsr-table-td">{fmtNum(r.Actual_Growth, 3)}</td>
                  <td className="gsr-table-td">{fmtNum(r.Predicted_Growth, 3)}</td>
                  <td className="gsr-table-td">{fmtNum(r.Absolute_Error, 3)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
