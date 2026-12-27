"use client";

import { useEffect, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiGet, fmtNum } from "@/lib/api";
import { CautionBanner, ErrorState, LoadingState, PageHeader } from "@/components/UI";

interface CountrySummary {
  code: string;
  name: string;
  in_v1_original_study: boolean;
  in_v2_comparable_model_panel: boolean;
  energy_trade_position: string;
  avg_energy_dependency_pct: number | null;
  avg_gdp_growth_pct: number | null;
  avg_cpi_inflation_pct: number | null;
  coverage_years: Record<string, number>;
  data_note: string;
}

interface CountryDetail {
  summary: CountrySummary;
  timeseries: {
    Year: number;
    Energy_Dependency: number | null;
    Agriculture_Growth: number | null;
    Manufacturing_Growth: number | null;
    GDP_Growth: number | null;
    CPI_Inflation: number | null;
  }[];
}

export default function CountriesPage() {
  const [countries, setCountries] = useState<CountrySummary[]>([]);
  const [selected, setSelected] = useState("IND");
  const [detail, setDetail] = useState<CountryDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiGet<{ countries: CountrySummary[] }>("/api/countries")
      .then((d) => setCountries(d.countries))
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load countries"));
  }, []);

  useEffect(() => {
    apiGet<CountryDetail>(`/api/countries/${selected}`)
      .then(setDetail)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load country details"));
  }, [selected]);

  if (error) return <ErrorState message={error} />;
  if (!countries.length) return <LoadingState />;

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Five-Country Risk Analysis"
        title="India, Japan, South Africa, China & United States"
        description="Authentic World Bank WDI coverage (2000–2024). The original 3-country core (IND, JPN, ZAF) is preserved separately from the expanded v2 dataset."
      />

      <CautionBanner title="Transparent Coverage Note">
        China (CHN) has complete 25/25-year World Bank coverage for Energy Dependency, Agriculture, GDP Growth, CPI Inflation, and Energy Use/Capita, but <strong>0 observations for Manufacturing constant LCU (NV.IND.MANF.KN)</strong>. Comparable multi-sector modelling therefore validates 4/5 countries (IND, JPN, USA, ZAF; 92 rows).
      </CautionBanner>

      {/* Country Selector Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3.5">
        {countries.map((c) => {
          const active = c.code === selected;
          return (
            <button
              key={c.code}
              type="button"
              onClick={() => setSelected(c.code)}
              className={`text-left gsr-card p-4 transition-all border-2 ${
                active ? "border-tealaccent-600 ring-2 ring-tealaccent-600/15" : "border-slate-200 hover:border-slate-300"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-tealaccent-600">{c.code}</span>
                <span className={c.in_v2_comparable_model_panel ? "gsr-badge-verified" : "gsr-badge-caution"}>
                  {c.in_v2_comparable_model_panel ? "Validated" : "Partial"}
                </span>
              </div>
              <div className="text-base font-semibold text-navy-900 mt-1">{c.name}</div>
              <div className="text-[11px] text-slate-500 mt-1">{c.energy_trade_position}</div>
              <div className="text-xs font-medium text-slate-700 mt-2">
                Avg Dep: {fmtNum(c.avg_energy_dependency_pct, 1)}%
              </div>
            </button>
          );
        })}
      </div>

      {/* Selected Country Detail */}
      {detail && (
        <div className="space-y-6">
          <div className="gsr-card p-5 sm:p-6">
            <div className="flex flex-wrap items-start justify-between gap-4 mb-4">
              <div>
                <h2 className="text-lg font-bold text-navy-900">
                  {detail.summary.name} ({detail.summary.code})
                </h2>
                <p className="text-xs text-slate-600 mt-1">{detail.summary.data_note}</p>
              </div>
              <div className="flex gap-2 text-xs">
                <span className="px-2.5 py-1 rounded-md bg-slate-100 text-slate-700 font-medium">
                  Ag: {detail.summary.coverage_years.Agriculture}/25 yrs
                </span>
                <span className={`px-2.5 py-1 rounded-md font-medium ${detail.summary.coverage_years.Manufacturing > 0 ? "bg-emerald-50 text-emerald-800" : "bg-rose-50 text-rose-800"}`}>
                  Mfg: {detail.summary.coverage_years.Manufacturing}/25 yrs
                </span>
                <span className="px-2.5 py-1 rounded-md bg-slate-100 text-slate-700 font-medium">
                  Energy Dep: {detail.summary.coverage_years.Energy_Dependency}/25 yrs
                </span>
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div>
                <h3 className="text-sm font-semibold text-navy-900 mb-2">
                  Net Energy Imports (% of Energy Use)
                </h3>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={detail.timeseries}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                      <XAxis dataKey="Year" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} unit="%" />
                      <ReferenceLine y={0} stroke="#64748b" strokeDasharray="3 3" />
                      <Tooltip />
                      <Line type="monotone" dataKey="Energy_Dependency" name="Net Energy Imports (%)" stroke="#0f1e36" strokeWidth={2} dot={{ r: 2.5 }} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div>
                <h3 className="text-sm font-semibold text-navy-900 mb-2">
                  Sector &amp; GDP Annual Real Growth (%)
                </h3>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={detail.timeseries.filter((r) => r.Year >= 2001)}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                      <XAxis dataKey="Year" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} unit="%" />
                      <ReferenceLine y={0} stroke="#64748b" strokeDasharray="3 3" />
                      <Tooltip />
                      <Legend wrapperStyle={{ fontSize: 11 }} />
                      <Line type="monotone" dataKey="Agriculture_Growth" name="Agriculture (%)" stroke="#047857" strokeWidth={1.8} dot={false} />
                      <Line type="monotone" dataKey="Manufacturing_Growth" name="Manufacturing (%)" stroke="#0e7490" strokeWidth={1.8} dot={false} />
                      <Line type="monotone" dataKey="GDP_Growth" name="GDP (%)" stroke="#b45309" strokeWidth={1.4} strokeDasharray="4 4" dot={false} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
