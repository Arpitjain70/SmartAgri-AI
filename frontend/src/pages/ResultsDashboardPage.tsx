import { useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Droplets,
  FileDown,
  Info,
  Loader2,
  ShieldAlert,
  Sprout,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { downloadPdfReport } from '../api/client';
import type { AssessmentResponse } from '../types/api';

interface ResultsDashboardPageProps {
  assessment: AssessmentResponse | null;
  onGoAssess: () => void;
}

function ProvenanceBadge({ label }: { label: string }) {
  return (
    <span className="inline-flex items-center rounded-full bg-emerald-100/80 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-900 border border-emerald-200">
      {label}
    </span>
  );
}

export function ResultsDashboardPage({ assessment, onGoAssess }: ResultsDashboardPageProps) {
  const [downloading, setDownloading] = useState(false);

  if (!assessment) {
    return (
      <div className="glass-card rounded-3xl p-10 text-center space-y-4">
        <Sprout className="h-10 w-10 text-emerald-700 mx-auto" />
        <h2 className="text-xl font-bold text-emerald-950">No Assessment Run Yet</h2>
        <p className="text-sm text-slate-600 max-w-md mx-auto">
          Submit soil, weather, and crop details in the Field Assessment tab to view SHAP-explained crop recommendations, FAO-56 water balance, and fuzzy irrigation rules.
        </p>
        <button
          onClick={onGoAssess}
          className="rounded-xl bg-emerald-800 px-5 py-2.5 text-sm font-semibold text-white hover:bg-emerald-700 cursor-pointer"
        >
          Go to Field Assessment
        </button>
      </div>
    );
  }

  const crop = assessment.crop_recommendation;
  const irr = assessment.irrigation_assessment;
  const fao = irr.fao56;
  const fuzzy = irr.fuzzy;

  const handleDownloadPdf = async () => {
    setDownloading(true);
    try {
      await downloadPdfReport(assessment);
    } finally {
      setDownloading(false);
    }
  };

  const shapChartData = (crop.feature_drivers_shap ?? []).map((d) => ({
    feature: `${d.feature} (${d.input_value})`,
    shap: d.shap_contribution,
  }));

  const urgencyColor =
    (fuzzy?.urgency_score ?? 0) >= 66
      ? 'text-red-700 bg-red-50 border-red-200'
      : (fuzzy?.urgency_score ?? 0) >= 44
        ? 'text-amber-700 bg-amber-50 border-amber-200'
        : 'text-emerald-800 bg-emerald-50 border-emerald-200';

  return (
    <div className="space-y-8 pb-12">
      {/* Header & PDF Action */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-emerald-950">Decision-Support Results & Explanation</h2>
          <p className="text-xs text-slate-500 mt-1">
            Generated {assessment.generated_at} • Weather source: {assessment.resolved_weather.weather_source}
          </p>
        </div>
        <button
          onClick={handleDownloadPdf}
          disabled={downloading}
          className="inline-flex items-center gap-2 rounded-xl bg-emerald-800 px-4 py-2.5 text-sm font-semibold text-white shadow hover:bg-emerald-700 disabled:opacity-60 cursor-pointer"
        >
          {downloading ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileDown className="h-4 w-4" />}
          Download Personalized PDF Report
        </button>
      </div>

      {/* Reliability & Missing Input Warnings */}
      {assessment.reliability_warnings.length > 0 && (
        <div className="rounded-2xl border border-amber-200 bg-amber-50/90 p-4 space-y-1.5">
          <div className="flex items-center gap-2 text-sm font-semibold text-amber-900">
            <Info className="h-4 w-4 shrink-0" /> Provenance & Data Completeness Notes
          </div>
          <ul className="list-disc pl-5 text-xs text-amber-900 space-y-1">
            {assessment.reliability_warnings.map((w) => (
              <li key={w}>{w}</li>
            ))}
          </ul>
        </div>
      )}

      {/* PANEL A: CROP RECOMMENDATION RESULTS */}
      <section className="glass-card rounded-3xl p-6 md:p-8 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
          <div className="flex items-center gap-2.5">
            <div className="rounded-xl bg-emerald-100 p-2 text-emerald-800">
              <Sprout className="h-5 w-5" />
            </div>
            <div>
              <h3 className="text-lg font-bold text-emerald-950">Module 1: Candidate Crop Recommendation</h3>
              <p className="text-xs text-slate-500">Supervised classification on 7 soil & climatic attributes</p>
            </div>
          </div>
          <ProvenanceBadge label={`ML Classifier: ${crop.model_used ?? 'N/A'}`} />
        </div>

        {crop.status !== 'ok' ? (
          <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 text-sm text-slate-700">
            {crop.message}
          </div>
        ) : (
          <>
            {crop.ood_check?.is_out_of_distribution && (
              <div className="rounded-2xl border border-red-200 bg-red-50 p-4 space-y-1">
                <div className="flex items-center gap-2 text-sm font-bold text-red-800">
                  <ShieldAlert className="h-4 w-4" /> Out-of-Distribution Input Warning (Mahalanobis D = {crop.ood_check.mahalanobis_distance}, P99 = {crop.ood_check.mahalanobis_p99_threshold})
                </div>
                <p className="text-xs text-red-700">
                  {crop.ood_check.warnings.join(' • ') || 'Feature combination lies outside the 99th percentile training envelope.'}
                </p>
              </div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              {/* Primary + Alternatives */}
              <div className="space-y-4">
                <div className="rounded-2xl bg-gradient-to-br from-emerald-900 to-emerald-700 p-5 text-white">
                  <p className="text-xs uppercase tracking-wider text-emerald-200 font-semibold">Primary Candidate Crop</p>
                  <p className="text-3xl font-bold capitalize mt-1">{crop.recommended_crop}</p>
                  <p className="text-sm text-emerald-100 mt-2">
                    Model Class Probability: <strong>{((crop.model_probability ?? 0) * 100).toFixed(1)}%</strong>
                  </p>
                  <p className="text-[11px] text-emerald-200/90 mt-2">
                    *Statistical match to training labels — not a guarantee of yield or profitability.
                  </p>
                </div>

                <div className="rounded-2xl border border-slate-200 bg-white p-4 space-y-2.5">
                  <p className="text-xs font-bold uppercase tracking-wider text-slate-500">Alternative Suitable Candidates</p>
                  {(crop.alternatives ?? []).map((alt) => (
                    <div key={alt.crop} className="flex items-center justify-between text-sm">
                      <span className="capitalize font-medium text-slate-800">{alt.crop}</span>
                      <span className="text-xs font-semibold text-emerald-800 bg-emerald-50 px-2.5 py-0.5 rounded-full">
                        {(alt.model_probability * 100).toFixed(1)}%
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Local SHAP Explanation Chart */}
              <div className="lg:col-span-2 rounded-2xl border border-slate-200 bg-white p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <h4 className="text-sm font-bold text-emerald-950">Local SHAP Feature Attributions (Why this crop?)</h4>
                  <ProvenanceBadge label="SHAP TreeExplainer" />
                </div>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={shapChartData} layout="vertical" margin={{ left: 30, right: 20 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis type="number" tick={{ fontSize: 11 }} />
                      <YAxis dataKey="feature" type="category" width={125} tick={{ fontSize: 11 }} />
                      <Tooltip formatter={(v: number) => [v.toFixed(4), 'SHAP Contribution']} />
                      <Bar dataKey="shap" radius={[0, 4, 4, 0]}>
                        {shapChartData.map((entry, idx) => (
                          <Cell key={idx} fill={entry.shap >= 0 ? '#2d6a4f' : '#d62828'} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
                <p className="text-xs text-slate-500">
                  Positive bars (green) push the model toward <strong>{crop.recommended_crop}</strong>; negative bars (red) push toward alternative crops.
                </p>
              </div>
            </div>

            <div className="rounded-xl bg-slate-50 border border-slate-200 p-3.5 text-xs text-slate-600 space-y-1">
              {crop.cautions.map((c) => (
                <p key={c} className="flex items-start gap-2">
                  <AlertTriangle className="h-3.5 w-3.5 text-amber-600 shrink-0 mt-0.5" /> {c}
                </p>
              ))}
            </div>
          </>
        )}
      </section>

      {/* PANEL B: SMART IRRIGATION DASHBOARD */}
      <section className="glass-card rounded-3xl p-6 md:p-8 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
          <div className="flex items-center gap-2.5">
            <div className="rounded-xl bg-sky-100 p-2 text-sky-800">
              <Droplets className="h-5 w-5" />
            </div>
            <div>
              <h3 className="text-lg font-bold text-emerald-950">Module 2: Precision Irrigation & FAO-56 Water Balance</h3>
              <p className="text-xs text-slate-500">
                Evaluated for crop: <strong className="capitalize">{irr.crop_used_for_kc ?? 'reference'}</strong> ({fao?.crop_stage ?? 'mid_season'})
              </p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <ProvenanceBadge label="FAO-56 Penman-Monteith" />
            <ProvenanceBadge label="27-Rule Mamdani FIS" />
          </div>
        </div>

        {/* Metrics Separation: Urgency vs Net ETc Requirement vs Gross Application */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className={`rounded-2xl border p-5 ${urgencyColor}`}>
            <p className="text-xs font-semibold uppercase tracking-wider">1. Fuzzy Irrigation Urgency</p>
            <p className="text-3xl font-bold mt-1">
              {fuzzy?.urgency_score !== null && fuzzy?.urgency_score !== undefined ? `${fuzzy.urgency_score} / 100` : 'Unavailable'}
            </p>
            <p className="text-sm font-semibold mt-1">{fuzzy?.urgency_category}</p>
            <p className="text-xs mt-2 opacity-90">{fuzzy?.recommended_timing}</p>
          </div>

          <div className="rounded-2xl border border-sky-200 bg-sky-50/70 p-5 text-sky-950">
            <p className="text-xs font-semibold uppercase tracking-wider text-sky-800">2. Net Crop Water Requirement</p>
            <p className="text-3xl font-bold mt-1">
              {fao?.net_irrigation_req_mm_day !== undefined ? `${fao.net_irrigation_req_mm_day} mm/day` : 'N/A'}
            </p>
            <p className="text-xs text-sky-900 mt-2">
              ET0 = {fao?.et0_mm_day ?? '—'} mm/d × Kc ({fao?.kc ?? '—'}) = <strong>ETc {fao?.etc_mm_day ?? '—'} mm/d</strong> − Eff. Rain ({fao?.effective_rainfall_mm_day ?? '—'} mm/d)
            </p>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-5">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">3. Gross Application (Efficiency-Adjusted)</p>
            {fao?.gross_irrigation_mm_day !== null && fao?.gross_irrigation_mm_day !== undefined ? (
              <>
                <p className="text-3xl font-bold text-emerald-950 mt-1">{fao.gross_irrigation_mm_day} mm/day</p>
                <p className="text-xs text-slate-600 mt-2">
                  ≈ {fao.gross_irrigation_liters_per_ha?.toLocaleString()} L/ha/day (Method eff: {((fao.irrigation_efficiency ?? 1) * 100).toFixed(0)}%)
                </p>
              </>
            ) : (
              <>
                <p className="text-lg font-bold text-slate-700 mt-2">Not Estimated</p>
                <p className="text-xs text-slate-500 mt-1">
                  Specify an irrigation method (drip/sprinkler/furrow/flood) to convert net depth into gross application without guessing.
                </p>
              </>
            )}
          </div>
        </div>

        {/* Activated Fuzzy Rules */}
        {fuzzy && fuzzy.activated_rules.length > 0 && (
          <div className="space-y-3">
            <h4 className="text-sm font-bold text-emerald-950">Activated Mamdani Fuzzy Rules ({fuzzy.activated_rules.length} fired)</h4>
            <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
                  <tr>
                    <th className="px-4 py-2.5">Rule</th>
                    <th className="px-4 py-2.5">Firing Strength</th>
                    <th className="px-4 py-2.5">IF Antecedent</th>
                    <th className="px-4 py-2.5">THEN Consequent</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {fuzzy.activated_rules.map((r) => (
                    <tr key={r.rule_id}>
                      <td className="px-4 py-2.5 font-bold text-emerald-900">{r.rule_id}</td>
                      <td className="px-4 py-2.5">
                        <div className="flex items-center gap-2">
                          <div className="w-20 h-2 bg-slate-100 rounded-full overflow-hidden">
                            <div className="h-full bg-emerald-600" style={{ width: `${Math.min(100, r.firing_strength * 100)}%` }} />
                          </div>
                          <span>{r.firing_strength.toFixed(2)}</span>
                        </div>
                      </td>
                      <td className="px-4 py-2.5 text-slate-700">{r.if_clause}</td>
                      <td className="px-4 py-2.5 font-semibold text-emerald-900">{r.then_clause}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* 7-day NASA Weather Trend if available */}
        {irr.weather_history_7d && irr.weather_history_7d.length > 0 && (
          <div className="rounded-2xl border border-slate-200 bg-white p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h4 className="text-sm font-bold text-emerald-950">Recent 7-Day Meteorological Context</h4>
              <ProvenanceBadge label="NASA POWER Telemetry" />
            </div>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={irr.weather_history_7d}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Line type="monotone" dataKey="T2M" name="Temp (°C)" stroke="#e76f51" strokeWidth={2} />
                  <Line type="monotone" dataKey="PRECTOTCORR" name="Rain (mm/d)" stroke="#2a9d8f" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {fao?.notes && fao.notes.length > 0 && (
          <div className="rounded-xl bg-slate-50 border border-slate-200 p-3.5 text-xs text-slate-600 space-y-1">
            {fao.notes.map((n) => (
              <p key={n} className="flex items-start gap-2">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-700 shrink-0 mt-0.5" /> {n}
              </p>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
