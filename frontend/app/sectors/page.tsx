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
import { CautionBanner, ErrorState, LoadingState, PageHeader } from "@/components/UI";

interface SectorMetricRow {
  Model: string;
  MAE: number;
  RMSE: number;
  Saved_Evidence_MAE?: number;
  R2?: number;
}

interface SectorInfo {
  name: string;
  indicator_code: string;
  validated_v1: boolean;
  v1_countries: string[];
  v2_countries_available: string[];
  status: string;
  v1_metrics: SectorMetricRow[];
  v2_metrics: SectorMetricRow[];
}

export default function SectorsPage() {
  const [sectors, setSectors] = useState<SectorInfo[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiGet<{ sectors: SectorInfo[] }>("/api/sectors")
      .then((d) => setSectors(d.sectors))
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load sectors"));
  }, []);

  if (error) return <ErrorState message={error} />;
  if (!sectors.length) return <LoadingState />;

  const ag = sectors.find((s) => s.name === "Agriculture");
  const mfg = sectors.find((s) => s.name === "Manufacturing");
  const trn = sectors.find((s) => s.name === "Transportation");

  const v1Chart = (ag?.v1_metrics ?? []).map((row) => {
    const mRow = mfg?.v1_metrics.find((m) => m.Model === row.Model);
    return {
      Model: row.Model,
      Agriculture_MAE: row.MAE,
      Manufacturing_MAE: mRow?.MAE ?? 0,
    };
  });

  const v2Chart = (ag?.v2_metrics ?? []).map((row) => {
    const mRow = mfg?.v2_metrics.find((m) => m.Model === row.Model);
    return {
      Model: row.Model,
      Agriculture_MAE: row.MAE,
      Manufacturing_MAE: mRow?.MAE ?? 0,
    };
  });

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Sector Vulnerability"
        title="Agriculture vs Manufacturing — Empirical Sector Performance"
        description="Sector-level evaluation across the original 3-country core (IND, JPN, ZAF; n = 21 per sector) and the 4-validated-country v2 panel (IND, JPN, USA, ZAF; n = 28 per sector)."
      />

      {trn && (
        <CautionBanner title="Transportation Not Validated">
          Indicator <code>{trn.indicator_code}</code> returned <strong>0 observations</strong> from the World Bank WDI API across all five countries (2000–2024). In strict accordance with scientific integrity rules, Transportation is neither modelled nor claimed as experimentally validated.
        </CautionBanner>
      )}

      {/* Sector Status Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {sectors.map((s) => (
          <div key={s.name} className="gsr-card p-5">
            <div className="flex items-center justify-between gap-2">
              <div className="font-semibold text-base text-navy-900">{s.name}</div>
              <span className={s.validated_v1 ? "gsr-badge-verified" : "gsr-badge-unavailable"}>
                {s.validated_v1 ? "Validated" : "Unavailable"}
              </span>
            </div>
            <div className="text-xs font-mono text-slate-500 mt-1">{s.indicator_code}</div>
            <p className="text-xs text-slate-600 mt-2.5 leading-relaxed">{s.status}</p>
            <div className="mt-3 pt-3 border-t border-slate-100 text-[11px] text-slate-500 space-y-1">
              <div>v1 Countries: {s.v1_countries.length ? s.v1_countries.join(", ") : "None"}</div>
              <div>v2 WDI Available: {s.v2_countries_available.length ? s.v2_countries_available.join(", ") : "None"}</div>
            </div>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="gsr-card p-5 sm:p-6">
          <h2 className="text-base font-semibold text-navy-900 mb-1">
            v1 Original Study — Sector MAE (2018–2024, n = 21 each)
          </h2>
          <p className="text-xs text-slate-500 mb-4">
            Notice sector asymmetry: Synchronisation_Aware slightly lowers Agriculture MAE while Family_Aware lowers Manufacturing MAE, yet neither beats Baseline overall.
          </p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={v1Chart}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                <XAxis dataKey="Model" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="Agriculture_MAE" name="Agriculture MAE" fill="#047857" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Manufacturing_MAE" name="Manufacturing MAE" fill="#0f1e36" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="gsr-card p-5 sm:p-6">
          <h2 className="text-base font-semibold text-navy-900 mb-1">
            v2 Expanded Comparable Panel — Sector MAE (n = 28 each)
          </h2>
          <p className="text-xs text-slate-500 mb-4">
            IND, JPN, USA, ZAF (China excluded from Mfg comparable model due to missing NV.IND.MANF.KN).
          </p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={v2Chart}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                <XAxis dataKey="Model" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="Agriculture_MAE" name="Agriculture MAE" fill="#0e7490" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Manufacturing_MAE" name="Manufacturing MAE" fill="#b45309" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Tables */}
      <div className="gsr-card overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h2 className="text-base font-semibold text-navy-900">
            v1 Recomputed Sector Metrics vs Saved Evidence
          </h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr>
                <th className="gsr-table-th">Sector</th>
                <th className="gsr-table-th">Model</th>
                <th className="gsr-table-th">Recomputed MAE</th>
                <th className="gsr-table-th">Saved Evidence MAE</th>
                <th className="gsr-table-th">RMSE</th>
                <th className="gsr-table-th">R²</th>
              </tr>
            </thead>
            <tbody>
              {[...(ag?.v1_metrics ?? []), ...(mfg?.v1_metrics ?? [])].map((r, i) => (
                <tr key={i}>
                  <td className="gsr-table-td font-medium">{i < 4 ? "Agriculture" : "Manufacturing"}</td>
                  <td className="gsr-table-td font-mono text-xs">{r.Model}</td>
                  <td className="gsr-table-td">{fmtNum(r.MAE, 5)}</td>
                  <td className="gsr-table-td">{fmtNum(r.Saved_Evidence_MAE, 5)}</td>
                  <td className="gsr-table-td">{fmtNum(r.RMSE, 5)}</td>
                  <td className="gsr-table-td">{fmtNum(r.R2, 4)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
