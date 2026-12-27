"use client";

import { useEffect, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiGet, fmtNum } from "@/lib/api";
import { ErrorState, LoadingState, PageHeader } from "@/components/UI";

interface EnergyResp {
  benchmarks: { key: string; column: string; label: string }[];
  train_period: string;
  test_period: string;
  thresholds: {
    Energy_Market: string;
    Training_95th_Pct_Threshold: number;
    Train_Shock_Months: number;
    Test_Shock_Months: number;
  }[];
  timeseries: Record<string, string | number | null>[];
  annual_disruptions: {
    Year: number;
    Months_Observed: number;
    Total_Market_Shocks: number;
    Months_With_2Plus_Shocks: number;
    Average_Markets_Shocked: number;
    Mean_Six_Market_GSR: number;
  }[];
}

const COLORS = ["#0f1e36", "#0e7490", "#b45309", "#be123c", "#047857", "#4338ca"];

export default function EnergyPage() {
  const [data, setData] = useState<EnergyResp | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [active, setActive] = useState<string[]>(["Brent", "US_Gas", "Europe_Gas", "Japan_LNG"]);
  const [startYear, setStartYear] = useState("2000");

  useEffect(() => {
    apiGet<EnergyResp>("/api/energy-markets")
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load energy data"));
  }, []);

  if (error) return <ErrorState message={error} />;
  if (!data) return <LoadingState />;

  const toggle = (key: string) => {
    setActive((prev) =>
      prev.includes(key) ? (prev.length > 1 ? prev.filter((k) => k !== key) : prev) : [...prev, key]
    );
  };

  const filtered = data.timeseries.filter((r) => String(r.date) >= `${startYear}-01`);

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Energy Market Intelligence"
        title="Six Global Energy Benchmarks"
        description={`Historical indexed price trends, backward-looking 12-month volatility, and training-only 95th-percentile disruption detection (Train: ${data.train_period} | Test: ${data.test_period}).`}
      />

      {/* Controls */}
      <div className="gsr-card p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap gap-2">
          {data.benchmarks.map((b, i) => {
            const on = active.includes(b.key);
            return (
              <button
                key={b.key}
                type="button"
                onClick={() => toggle(b.key)}
                className={`px-3 py-1.5 rounded-full text-xs font-medium border transition-colors ${
                  on
                    ? "text-white border-transparent"
                    : "bg-white text-slate-600 border-slate-300 hover:bg-slate-50"
                }`}
                style={on ? { backgroundColor: COLORS[i % COLORS.length] } : undefined}
              >
                {b.label}
              </button>
            );
          })}
        </div>
        <div className="flex items-center gap-2 text-xs text-slate-600">
          <span>From year:</span>
          <select
            value={startYear}
            onChange={(e) => setStartYear(e.target.value)}
            className="border border-slate-300 rounded-md px-2.5 py-1.5 bg-white text-navy-900 font-medium"
          >
            <option value="1984">1984</option>
            <option value="2000">2000</option>
            <option value="2010">2010</option>
            <option value="2018">2018</option>
          </select>
        </div>
      </div>

      {/* Indexed Prices */}
      <div className="gsr-card p-5 sm:p-6">
        <h2 className="text-base font-semibold text-navy-900 mb-3">
          Indexed Monthly Benchmark Prices (Common Start = 100)
        </h2>
        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={filtered} margin={{ top: 10, right: 20, left: 0, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} minTickGap={34} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              {data.benchmarks.map((b, i) =>
                active.includes(b.key) ? (
                  <Line key={b.key} type="monotone" dataKey={`${b.key}_index`} name={b.label} stroke={COLORS[i % COLORS.length]} dot={false} strokeWidth={1.6} />
                ) : null
              )}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Volatility */}
      <div className="gsr-card p-5 sm:p-6">
        <h2 className="text-base font-semibold text-navy-900 mb-3">
          12-Month Rolling Monthly Return Volatility (Backward-Looking)
        </h2>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={filtered} margin={{ top: 10, right: 20, left: 0, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} minTickGap={34} />
              <YAxis tick={{ fontSize: 11 }} unit="%" />
              <Tooltip />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              {data.benchmarks.map((b, i) =>
                active.includes(b.key) ? (
                  <Line key={b.key} type="monotone" dataKey={`${b.key}_vol`} name={b.label} stroke={COLORS[i % COLORS.length]} dot={false} strokeWidth={1.4} />
                ) : null
              )}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Thresholds Table */}
      <div className="gsr-card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h2 className="text-base font-semibold text-navy-900">
            Training-Only 95th-Percentile Monthly Shock Thresholds
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Test-period returns are never used to determine shock thresholds.
          </p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr>
                <th className="gsr-table-th">Energy Market</th>
                <th className="gsr-table-th">95th-Pct Threshold (%)</th>
                <th className="gsr-table-th">Train Shock Months</th>
                <th className="gsr-table-th">Test Shock Months</th>
              </tr>
            </thead>
            <tbody>
              {data.thresholds.map((t) => (
                <tr key={t.Energy_Market}>
                  <td className="gsr-table-td font-medium text-navy-900">{t.Energy_Market}</td>
                  <td className="gsr-table-td">{fmtNum(t.Training_95th_Pct_Threshold, 4)}%</td>
                  <td className="gsr-table-td">{t.Train_Shock_Months}</td>
                  <td className="gsr-table-td">{t.Test_Shock_Months}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
