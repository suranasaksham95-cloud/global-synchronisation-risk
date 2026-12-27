"use client";

import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Cpu, Play } from "lucide-react";
import { apiGet, apiPost, fmtNum } from "@/lib/api";
import { CautionBanner, ErrorState, KpiCard, LoadingState, PageHeader } from "@/components/UI";

interface ModelCatalogItem {
  sector: string;
  model_name: string;
  track: string;
  numeric_features: string[];
}

interface PredictionRecord {
  Country: string;
  Year?: number;
  Target_Year?: number;
  Sector: string;
  Model: string;
  Actual_Growth: number | null;
  Predicted_Growth: number;
  Error?: number;
  Absolute_Error?: number;
  Uncalibrated_P10_Bound?: number;
  Uncalibrated_P90_Bound?: number;
}

interface PredictResponse {
  mode: string;
  country: string;
  sector: string;
  model: string;
  estimate_label?: string;
  metrics?: {
    n: number;
    MAE: number | null;
    RMSE: number | null;
    Mean_Error: number | null;
    R2: number | null;
    R2_Note: string;
  };
  records: PredictionRecord[];
  model_comparison?: {
    Model: string;
    n: number;
    MAE: number;
    RMSE: number;
    R2: number | null;
  }[];
  coefficients: { Feature: string; Standardized_Coefficient: number }[];
  inputs_2024_used?: Record<string, number | string>[];
}

interface ScenarioResponse {
  Country: string;
  Country_Name: string;
  Sector: string;
  Model: string;
  Estimate_Type: string;
  Predicted_Growth: number;
  Uncalibrated_P10_Bound: number;
  Uncalibrated_P90_Bound: number;
  Inputs_Used: Record<string, number>;
  coefficients: { Feature: string; Standardized_Coefficient: number }[];
}

export default function PredictionLabPage() {
  const [catalog, setCatalog] = useState<{
    original_models: string[];
    extension_models: string[];
    models: ModelCatalogItem[];
  } | null>(null);

  const [country, setCountry] = useState("IND");
  const [sector, setSector] = useState("Agriculture");
  const [model, setModel] = useState("Baseline");
  const [version, setVersion] = useState<"v1_original_3country" | "v2_five_country">("v1_original_3country");
  const [mode, setMode] = useState<string>("holdout_2018_2024");

  const [scenarioInputs, setScenarioInputs] = useState<Record<string, number>>({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [predResult, setPredResult] = useState<PredictResponse | null>(null);
  const [scenResult, setScenResult] = useState<ScenarioResponse | null>(null);

  useEffect(() => {
    apiGet<{
      original_models: string[];
      extension_models: string[];
      models: ModelCatalogItem[];
    }>("/api/models")
      .then(setCatalog)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load models catalog"));
  }, []);

  // Load observed-2024 defaults when switching into scenario mode
  useEffect(() => {
    if (mode !== "custom_scenario" || !catalog) return;
    const item = catalog.models.find((m) => m.sector === sector && m.model_name === model);
    if (!item) return;
    const c = ["IND", "JPN", "ZAF"].includes(country) ? country : "IND";
    apiGet<{ defaults: Record<string, number> }>(`/api/scenario-defaults/${c}`)
      .then((res) => {
        const next: Record<string, number> = {};
        item.numeric_features.forEach((f) => {
          next[f] = Number((res.defaults[f] ?? 0).toFixed(3));
        });
        setScenarioInputs(next);
      })
      .catch(() => {
        const next: Record<string, number> = {};
        item.numeric_features.forEach((f) => {
          next[f] = 0;
        });
        setScenarioInputs(next);
      });
  }, [mode, country, sector, model, catalog]);

  const runAnalysis = async () => {
    setLoading(true);
    setError(null);
    try {
      if (mode === "custom_scenario") {
        setPredResult(null);
        const scenCountry = ["IND", "JPN", "ZAF"].includes(country) ? country : "IND";
        const res = await apiPost<ScenarioResponse>("/api/analyse-scenario", {
          country: scenCountry,
          sector,
          model,
          target_year_label: 2026,
          inputs: scenarioInputs,
        });
        setScenResult(res);
      } else {
        setScenResult(null);
        const res = await apiPost<PredictResponse>("/api/predict", {
          country,
          sector,
          model,
          version,
          mode,
        });
        setPredResult(res);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Prediction request failed");
      setPredResult(null);
      setScenResult(null);
    } finally {
      setLoading(false);
    }
  };

  // Run initial prediction automatically once catalog is ready
  useEffect(() => {
    if (catalog && !predResult && !scenResult && !error) {
      runAnalysis();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [catalog]);

  if (!catalog) return <LoadingState label="Loading trained Ridge model registry..." />;

  const activeSpec = catalog.models.find((m) => m.sector === sector && m.model_name === model);
  const allModels = [...catalog.original_models, ...catalog.extension_models];

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="AI Prediction Laboratory"
        title="Live Ridge Regression Inference & Scenario Explorer"
        description="Connected directly to the persisted scikit-learn Ridge(alpha=1.0) pipelines in FastAPI. Select country, sector, model, and evaluation or scenario mode."
      />

      {/* Controls */}
      <div className="gsr-card p-5 space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3.5">
          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Research Version
            </label>
            <select
              value={version}
              onChange={(e) => {
                const v = e.target.value as "v1_original_3country" | "v2_five_country";
                setVersion(v);
                if (v === "v1_original_3country" && !["IND", "JPN", "ZAF"].includes(country)) {
                  setCountry("IND");
                }
              }}
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm bg-white"
            >
              <option value="v1_original_3country">v1 Original (IND, JPN, ZAF)</option>
              <option value="v2_five_country">v2 Expansion (incl. USA)</option>
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Country
            </label>
            <select
              value={country}
              onChange={(e) => setCountry(e.target.value)}
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm bg-white"
            >
              <option value="IND">India (IND)</option>
              <option value="JPN">Japan (JPN)</option>
              <option value="ZAF">South Africa (ZAF)</option>
              {version === "v2_five_country" && <option value="USA">United States (USA)</option>}
              {version === "v2_five_country" && <option value="CHN">China (CHN — Partial)</option>}
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Sector (Validated Only)
            </label>
            <select
              value={sector}
              onChange={(e) => setSector(e.target.value)}
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm bg-white"
            >
              <option value="Agriculture">Agriculture</option>
              <option value="Manufacturing">Manufacturing</option>
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Model Configuration
            </label>
            <select
              value={model}
              onChange={(e) => setModel(e.target.value)}
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm bg-white"
            >
              {allModels.map((m) => (
                <option key={m} value={m}>
                  {m} {catalog.original_models.includes(m) ? "(Orig)" : "(Ext)"}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1">
              Analysis Mode
            </label>
            <select
              value={mode}
              onChange={(e) => setMode(e.target.value)}
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm bg-white"
            >
              <option value="holdout_2018_2024">Historical Holdout (2018–2024)</option>
              <option value="expanding_backtest_2013_2024">Expanding Backtest (2013–2024)</option>
              <option value="rolling_backtest_2012_2024">Rolling 10-Yr Backtest (2012–2024)</option>
              <option value="estimate_2025_observed_2024">2025 Estimate (Observed 2024 Inputs)</option>
              <option value="custom_scenario">Custom Stress Scenario (Assumptions)</option>
            </select>
          </div>
        </div>

        {/* Custom Scenario Input Form */}
        {mode === "custom_scenario" && activeSpec && (
          <div className="pt-3 border-t border-slate-100">
            <div className="text-xs font-semibold text-navy-900 mb-2.5 flex items-center gap-1.5">
              <Cpu className="h-3.5 w-3.5 text-tealaccent-600" />
              Explicit Prior-Year Scenario Assumptions (Pre-filled with Observed 2024 Values)
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
              {activeSpec.numeric_features.map((feat) => (
                <div key={feat}>
                  <label className="block text-[11px] font-mono text-slate-600 mb-1 truncate" title={feat}>
                    {feat}
                  </label>
                  <input
                    type="number"
                    step="0.5"
                    value={scenarioInputs[feat] ?? 0}
                    onChange={(e) =>
                      setScenarioInputs((prev) => ({
                        ...prev,
                        [feat]: Number(e.target.value),
                      }))
                    }
                    className="w-full border border-slate-300 rounded-md px-2.5 py-1.5 text-sm font-mono"
                  />
                </div>
              ))}
            </div>
          </div>
        )}

        <div className="flex items-center justify-between pt-1">
          <p className="text-xs text-slate-500">
            Transportation (NV.SRV.TRAN.KN) is unavailable in World Bank WDI and excluded.
          </p>
          <button
            type="button"
            onClick={runAnalysis}
            disabled={loading}
            className="inline-flex items-center gap-2 bg-navy-900 hover:bg-navy-800 disabled:opacity-50 text-white text-sm font-semibold px-5 py-2.5 rounded-lg transition-colors"
          >
            <Play className="h-4 w-4" />
            {loading ? "Running Model..." : "Run Prediction"}
          </button>
        </div>
      </div>

      {error && <ErrorState message={error} />}

      {/* Historical / Backtest / 2025 Output */}
      {predResult && (
        <div className="space-y-6">
          {predResult.estimate_label && (
            <CautionBanner title="Out-of-Sample Estimate (No Actual 2025 Target Yet)">
              {predResult.estimate_label}. Inputs are authentic observed 2024 World Bank WDI &amp; CMO values; bounds are uncalibrated training residual P10–P90 spreads.
            </CautionBanner>
          )}

          {predResult.metrics && (
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              <KpiCard label="Evaluated Rows" value={String(predResult.metrics.n)} sub={`${predResult.country} · ${predResult.sector}`} />
              <KpiCard label="MAE" value={`${fmtNum(predResult.metrics.MAE, 3)} pp`} sub={`Model: ${predResult.model}`} />
              <KpiCard label="RMSE" value={`${fmtNum(predResult.metrics.RMSE, 3)} pp`} sub={`Mean Err: ${fmtNum(predResult.metrics.Mean_Error, 3)}`} />
              <KpiCard label="R²" value={fmtNum(predResult.metrics.R2, 3)} sub={predResult.metrics.R2_Note} />
            </div>
          )}

          {/* Actual vs Predicted Chart */}
          <div className="gsr-card p-5 sm:p-6">
            <h2 className="text-base font-semibold text-navy-900 mb-3">
              {predResult.model} — {predResult.country} {predResult.sector}
            </h2>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={predResult.records}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                  <XAxis dataKey={predResult.records[0]?.Target_Year ? "Target_Year" : "Year"} tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} unit="%" />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  {predResult.records.some((r) => r.Actual_Growth !== null) && (
                    <Line type="monotone" dataKey="Actual_Growth" name="Actual Growth (%)" stroke="#0f1e36" strokeWidth={2.2} dot={{ r: 4 }} />
                  )}
                  <Line type="monotone" dataKey="Predicted_Growth" name="Predicted Growth (%)" stroke="#0e7490" strokeWidth={2.2} strokeDasharray="5 4" dot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Model Comparison on Identical Selection */}
          {predResult.model_comparison && predResult.model_comparison.length > 0 && (
            <div className="gsr-card p-5 sm:p-6">
              <h2 className="text-base font-semibold text-navy-900 mb-3">
                Original Four-Model Comparison on Identical Selection
              </h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={predResult.model_comparison}>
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
          )}

          {/* Records + Coefficients */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="gsr-card overflow-hidden">
              <div className="px-5 py-3.5 border-b border-slate-200 font-semibold text-sm text-navy-900">
                Row-Level Model Outputs
              </div>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr>
                      <th className="gsr-table-th">Year</th>
                      <th className="gsr-table-th">Actual (%)</th>
                      <th className="gsr-table-th">Predicted (%)</th>
                      <th className="gsr-table-th">Abs Error</th>
                    </tr>
                  </thead>
                  <tbody>
                    {predResult.records.map((r, i) => (
                      <tr key={i}>
                        <td className="gsr-table-td font-medium">{r.Target_Year ?? r.Year}</td>
                        <td className="gsr-table-td">{fmtNum(r.Actual_Growth, 3)}</td>
                        <td className="gsr-table-td font-semibold text-tealaccent-600">{fmtNum(r.Predicted_Growth, 3)}</td>
                        <td className="gsr-table-td">{fmtNum(r.Absolute_Error, 3)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {predResult.coefficients.length > 0 && (
              <div className="gsr-card overflow-hidden">
                <div className="px-5 py-3.5 border-b border-slate-200 font-semibold text-sm text-navy-900">
                  Standardized Ridge Coefficients (Real Trained Weights)
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr>
                        <th className="gsr-table-th">Feature</th>
                        <th className="gsr-table-th">Std Coefficient</th>
                      </tr>
                    </thead>
                    <tbody>
                      {predResult.coefficients.map((c) => (
                        <tr key={c.Feature}>
                          <td className="gsr-table-td font-mono text-xs">{c.Feature}</td>
                          <td className="gsr-table-td">{fmtNum(c.Standardized_Coefficient, 4)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Custom Scenario Output */}
      {scenResult && (
        <div className="space-y-6">
          <CautionBanner title="Scenario Estimate Only (Not Realized Forecast)">
            {scenResult.Estimate_Type}. Uncertainty bounds are uncalibrated training residual P10–P90 spreads.
          </CautionBanner>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <KpiCard
              label="Scenario Estimate"
              value={`${fmtNum(scenResult.Predicted_Growth, 2)}%`}
              sub={`${scenResult.Country_Name} · ${scenResult.Sector}`}
            />
            <KpiCard
              label="Uncalibrated Residual Band"
              value={`[${fmtNum(scenResult.Uncalibrated_P10_Bound, 2)}%, ${fmtNum(scenResult.Uncalibrated_P90_Bound, 2)}%]`}
              sub="Training P10–P90 error spread"
            />
            <KpiCard
              label="Model Used"
              value={scenResult.Model}
              sub="Trained on 2002–2024 authentic panel"
            />
          </div>
          <div className="gsr-card overflow-hidden">
            <div className="px-5 py-3.5 border-b border-slate-200 font-semibold text-sm text-navy-900">
              Standardized Ridge Coefficients Driving Scenario Output
            </div>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr>
                    <th className="gsr-table-th">Feature</th>
                    <th className="gsr-table-th">Std Coefficient</th>
                  </tr>
                </thead>
                <tbody>
                  {scenResult.coefficients.map((c) => (
                    <tr key={c.Feature}>
                      <td className="gsr-table-td font-mono text-xs">{c.Feature}</td>
                      <td className="gsr-table-td">{fmtNum(c.Standardized_Coefficient, 4)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
