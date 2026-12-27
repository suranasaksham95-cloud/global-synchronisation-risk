"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  ArrowRight,
  BarChart3,
  BookOpen,
  Cpu,
  Globe2,
  ShieldCheck,
  TrendingUp,
} from "lucide-react";
import { apiGet, fmtNum } from "@/lib/api";
import { KpiCard } from "@/components/UI";

interface OverviewData {
  name: string;
  tagline: string;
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
  };
  gsr_definitions: { id: string; name: string; scale: string; description: string }[];
  key_finding: string;
}

const BENCHMARKS = [
  { name: "Brent Crude", region: "Global Oil Benchmark", family: "Oil" },
  { name: "US Natural Gas", region: "Henry Hub Benchmark", family: "Natural Gas" },
  { name: "European Natural Gas", region: "TTF / Regional Benchmark", family: "Natural Gas" },
  { name: "Australian Coal", region: "Asia-Pacific Thermal Coal", family: "Coal" },
  { name: "South African Coal", region: "Richards Bay Benchmark", family: "Coal" },
  { name: "Japanese LNG", region: "East Asia Import Benchmark", family: "LNG / Natural Gas" },
];

const COUNTRIES = [
  { code: "IND", name: "India", role: "v1 Core · v2 Validated", note: "Net Energy Importer" },
  { code: "JPN", name: "Japan", role: "v1 Core · v2 Validated", note: "Heavy Net Importer" },
  { code: "ZAF", name: "South Africa", role: "v1 Core · v2 Validated", note: "Net Energy Exporter" },
  { code: "USA", name: "United States", role: "v2 Expansion · Validated", note: "Integrated Panel Complete" },
  { code: "CHN", name: "China", role: "v2 Expansion · Partial", note: "Ag/Energy Complete · Mfg N/A in WDI" },
];

export default function HomePage() {
  const [overview, setOverview] = useState<OverviewData | null>(null);

  useEffect(() => {
    apiGet<OverviewData>("/api/overview")
      .then(setOverview)
      .catch(() => setOverview(null));
  }, []);

  return (
    <div className="space-y-12">
      {/* Hero */}
      <section className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-navy-950 via-navy-900 to-tealaccent-600 text-white px-6 sm:px-12 py-14 sm:py-20 shadow-md">
        <div className="max-w-3xl">
          <div className="inline-flex items-center gap-2 rounded-full bg-white/10 border border-white/20 px-3 py-1 text-xs font-medium text-cyan-100 mb-5">
            <ShieldCheck className="h-3.5 w-3.5" />
            Reproducible Empirical Energy-Risk Research Platform
          </div>
          <h1 className="text-3xl sm:text-5xl font-bold tracking-tight leading-[1.12]">
            Global Synchronisation Risk
          </h1>
          <p className="mt-4 text-base sm:text-lg text-slate-200 leading-relaxed max-w-2xl">
            An AI-powered research framework investigating how synchronised global
            energy-market disruptions relate to economic-sector vulnerability.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link
              href="/dashboard"
              className="inline-flex items-center gap-2 bg-white text-navy-900 hover:bg-slate-100 font-semibold text-sm px-5 py-3 rounded-lg transition-colors"
            >
              Explore GSR Intelligence
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              href="/verification"
              className="inline-flex items-center gap-2 bg-white/10 hover:bg-white/20 border border-white/25 text-white font-semibold text-sm px-5 py-3 rounded-lg transition-colors"
            >
              <BookOpen className="h-4 w-4" />
              Explore Research Methodology
            </Link>
          </div>
        </div>
      </section>

      {/* Live Verified KPI Strip */}
      <section className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard
          label="Energy Benchmarks"
          value={overview ? String(overview.kpis.energy_benchmarks) : "—"}
          sub={
            overview
              ? `${overview.kpis.common_energy_months} common months (${overview.kpis.energy_date_start.slice(0, 7)}–${overview.kpis.energy_date_end.slice(0, 7)})`
              : "Connecting to FastAPI..."
          }
        />
        <KpiCard
          label="Original v1 Study"
          value={overview ? `${overview.kpis.v1_panel_rows} rows` : "—"}
          sub="IND, JPN, ZAF · 2002–2024"
        />
        <KpiCard
          label="Best Holdout Model"
          value={overview ? overview.kpis.best_v1_model : "—"}
          sub={overview ? `MAE ${fmtNum(overview.kpis.best_v1_mae)} pp (n = 42)` : "Recomputed live"}
        />
        <KpiCard
          label="Evidence Audit Delta"
          value={overview ? fmtNum(overview.kpis.max_evidence_mae_delta, 6) : "—"}
          sub="Max |recomputed − saved MAE|"
        />
      </section>

      {/* Problem & Objective */}
      <section className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="gsr-card p-6 sm:p-7">
          <div className="flex items-center gap-2 text-tealaccent-600 font-semibold text-xs uppercase tracking-wider mb-2">
            <TrendingUp className="h-4 w-4" /> Research Problem
          </div>
          <h2 className="gsr-section-heading mb-3">
            When Energy Markets Disrupt Together
          </h2>
          <p className="text-sm text-slate-600 leading-relaxed">
            Most traditional energy-macro studies analyse single commodities in
            isolation—typically crude oil. Real-world crises often involve simultaneous
            price surges across oil, natural gas, LNG, and coal. This platform tests
            rigorously whether measuring cross-market shock synchronisation improves
            short-horizon sector growth prediction beyond simpler historical baselines.
          </p>
        </div>
        <div className="gsr-card p-6 sm:p-7">
          <div className="flex items-center gap-2 text-tealaccent-600 font-semibold text-xs uppercase tracking-wider mb-2">
            <Cpu className="h-4 w-4" /> Research Objective &amp; Finding
          </div>
          <h2 className="gsr-section-heading mb-3">
            Honest, Leakage-Safe Evaluation
          </h2>
          <p className="text-sm text-slate-600 leading-relaxed">
            {overview?.key_finding ??
              "Using strictly lagged features, training-only 95th-percentile shock thresholds, and chronological holdouts (2002–2017 train, 2018–2024 test), all four Ridge Regression configurations are evaluated fairly against authentic World Bank data."}
          </p>
        </div>
      </section>

      {/* Six Energy Benchmarks */}
      <section>
        <div className="flex items-end justify-between gap-4 mb-4">
          <div>
            <h2 className="gsr-section-heading">Six Global Energy-Market Benchmarks</h2>
            <p className="text-sm text-slate-500 mt-1">
              Sourced from the official World Bank Commodity Markets monthly workbook.
            </p>
          </div>
          <Link href="/energy" className="text-xs font-semibold text-tealaccent-600 hover:underline whitespace-nowrap">
            View prices &amp; shocks →
          </Link>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {BENCHMARKS.map((b) => (
            <div key={b.name} className="gsr-card p-4 flex items-center justify-between">
              <div>
                <div className="font-semibold text-sm text-navy-900">{b.name}</div>
                <div className="text-xs text-slate-500 mt-0.5">{b.region}</div>
              </div>
              <span className="text-[11px] font-medium px-2.5 py-1 rounded-full bg-slate-100 text-slate-700">
                {b.family}
              </span>
            </div>
          ))}
        </div>
      </section>

      {/* Five-Country Prototype */}
      <section>
        <div className="flex items-end justify-between gap-4 mb-4">
          <div>
            <h2 className="gsr-section-heading flex items-center gap-2">
              <Globe2 className="h-5 w-5 text-tealaccent-600" />
              Five-Country Research Prototype
            </h2>
            <p className="text-sm text-slate-500 mt-1">
              Original three-country core preserved separately alongside authentic v2 expansion data.
            </p>
          </div>
          <Link href="/countries" className="text-xs font-semibold text-tealaccent-600 hover:underline whitespace-nowrap">
            Explore country risk →
          </Link>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3.5">
          {COUNTRIES.map((c) => (
            <Link
              key={c.code}
              href={`/countries?select=${c.code}`}
              className="gsr-card p-4 hover:border-tealaccent-600 transition-colors"
            >
              <div className="text-xs font-bold text-tealaccent-600">{c.code}</div>
              <div className="text-base font-semibold text-navy-900 mt-0.5">{c.name}</div>
              <div className="text-[11px] font-medium text-slate-700 mt-2">{c.role}</div>
              <div className="text-[11px] text-slate-500 mt-0.5">{c.note}</div>
            </Link>
          ))}
        </div>
      </section>

      {/* Four Model Configurations & Platform Links */}
      <section className="gsr-card p-6 sm:p-8">
        <div className="flex items-center gap-2 text-tealaccent-600 font-semibold text-xs uppercase tracking-wider mb-2">
          <BarChart3 className="h-4 w-4" /> AI Model Configurations
        </div>
        <h2 className="gsr-section-heading mb-4">
          Preserved Ridge Regression Framework (alpha = 1.0)
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          {[
            { name: "Baseline", desc: "Prior-year sector growth + country fixed effect." },
            { name: "Exposure-Aware", desc: "Baseline + lagged energy dependency & total shocks." },
            { name: "Synchronisation-Aware", desc: "Exposure-Aware + multi-market & average monthly shocks." },
            { name: "Family-Aware", desc: "Exposure-Aware + Oil, Gas (incl. LNG) & Coal shock-month counts." },
          ].map((m) => (
            <div key={m.name} className="rounded-lg bg-slate-50 border border-slate-200 p-4">
              <div className="font-semibold text-sm text-navy-900">{m.name}</div>
              <p className="text-xs text-slate-600 mt-1.5 leading-relaxed">{m.desc}</p>
            </div>
          ))}
        </div>
        <div className="flex flex-wrap gap-3 pt-2 border-t border-slate-100">
          <Link href="/predict" className="inline-flex items-center gap-1.5 text-sm font-semibold text-tealaccent-600 hover:underline">
            Open AI Prediction Laboratory <ArrowRight className="h-4 w-4" />
          </Link>
          <span className="text-slate-300">|</span>
          <Link href="/evidence" className="inline-flex items-center gap-1.5 text-sm font-semibold text-navy-900 hover:underline">
            Download Research Evidence Bundle <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </section>
    </div>
  );
}
