"use client";

import { useEffect, useState } from "react";
import { apiGet, fmtNum } from "@/lib/api";
import { CautionBanner, ErrorState, LoadingState, PageHeader } from "@/components/UI";

interface UncertaintyResp {
  disclaimer: string;
  holdout_hit_rates: {
    Model: string;
    Track: string;
    MAE: number;
    RMSE: number;
    Empirical_80pct_Band_Hit_Rate: number;
  }[];
  expanding_vs_rolling: {
    expanding: { Model: string; Backtest_Observations: number; MAE: number; RMSE: number }[];
    rolling: { Model: string; Backtest_Observations: number; MAE: number; RMSE: number }[];
  };
  limitations: string[];
}

export default function UncertaintyPage() {
  const [data, setData] = useState<UncertaintyResp | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiGet<UncertaintyResp>("/api/uncertainty")
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load uncertainty analysis"));
  }, []);

  if (error) return <ErrorState message={error} />;
  if (!data) return <LoadingState />;

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Uncertainty & Risk Analysis"
        title="Empirical Residual Spreads, Reliability & Scientific Limitations"
        description="Transparent documentation of prediction error variability, uncalibrated empirical bounds, sensitivity across rolling vs expanding windows, and strict scope boundaries."
      />

      <CautionBanner title="Uncalibrated Residual Intervals Only">
        {data.disclaimer}
      </CautionBanner>

      {/* Empirical Hit Rates */}
      <div className="gsr-card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h2 className="text-base font-semibold text-navy-900">
            Holdout Empirical Residual Interval Coverage (Training P10–P90 Spread, 2018–2024)
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Shows the actual fraction of held-out observations falling inside each model&apos;s training residual P10–P90 band.
          </p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr>
                <th className="gsr-table-th">Model</th>
                <th className="gsr-table-th">Track</th>
                <th className="gsr-table-th">MAE (pp)</th>
                <th className="gsr-table-th">RMSE (pp)</th>
                <th className="gsr-table-th">Empirical Band Coverage (%)</th>
              </tr>
            </thead>
            <tbody>
              {data.holdout_hit_rates.map((r) => (
                <tr key={r.Model}>
                  <td className="gsr-table-td font-mono text-xs font-medium">{r.Model}</td>
                  <td className="gsr-table-td">{r.Track}</td>
                  <td className="gsr-table-td">{fmtNum(r.MAE, 4)}</td>
                  <td className="gsr-table-td">{fmtNum(r.RMSE, 4)}</td>
                  <td className="gsr-table-td font-semibold">
                    {fmtNum(r.Empirical_80pct_Band_Hit_Rate * 100, 1)}%
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Expanding vs Rolling Sensitivity */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="gsr-card overflow-hidden">
          <div className="px-5 py-3.5 border-b border-slate-200 font-semibold text-sm text-navy-900">
            Expanding-Window Backtest (2013–2024, n = 72)
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr>
                  <th className="gsr-table-th">Model</th>
                  <th className="gsr-table-th">MAE</th>
                  <th className="gsr-table-th">RMSE</th>
                </tr>
              </thead>
              <tbody>
                {data.expanding_vs_rolling.expanding.map((r) => (
                  <tr key={r.Model}>
                    <td className="gsr-table-td font-mono text-xs">{r.Model}</td>
                    <td className="gsr-table-td">{fmtNum(r.MAE, 4)}</td>
                    <td className="gsr-table-td">{fmtNum(r.RMSE, 4)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="gsr-card overflow-hidden">
          <div className="px-5 py-3.5 border-b border-slate-200 font-semibold text-sm text-navy-900">
            Rolling 10-Year Backtest (2012–2024, n = 78)
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr>
                  <th className="gsr-table-th">Model</th>
                  <th className="gsr-table-th">MAE</th>
                  <th className="gsr-table-th">RMSE</th>
                </tr>
              </thead>
              <tbody>
                {data.expanding_vs_rolling.rolling.map((r) => (
                  <tr key={r.Model}>
                    <td className="gsr-table-td font-mono text-xs">{r.Model}</td>
                    <td className="gsr-table-td">{fmtNum(r.MAE, 4)}</td>
                    <td className="gsr-table-td">{fmtNum(r.RMSE, 4)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Limitations */}
      <div className="gsr-card p-6">
        <h2 className="text-base font-semibold text-navy-900 mb-3">
          Recorded Research Limitations &amp; Scope Boundaries
        </h2>
        <ul className="space-y-2 text-sm text-slate-700 list-disc pl-5">
          {data.limitations.map((lim, i) => (
            <li key={i}>{lim}</li>
          ))}
        </ul>
      </div>
    </div>
  );
}
