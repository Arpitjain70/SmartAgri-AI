import { useEffect, useState } from 'react';
import { Award, BookOpen, CheckCircle2, Database, Layers, Loader2 } from 'lucide-react';
import { artifactUrl, getResearchSummary } from '../api/client';
import type { ResearchSummary } from '../types/api';

export function ResearchDashboardPage() {
  const [data, setData] = useState<ResearchSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getResearchSummary()
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : 'Failed to load research summary'))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20 text-emerald-800 gap-2">
        <Loader2 className="h-5 w-5 animate-spin" /> Loading real experimental metrics...
      </div>
    );
  }

  if (error || !data) {
    return <div className="rounded-2xl border border-red-200 bg-red-50 p-6 text-sm text-red-800">{error}</div>;
  }

  const ml = data.ml_experiments;
  const irr = data.irrigation_experiments;
  const formal = irr.formal_verification as Record<string, string | number | boolean>;
  const sim = irr.nasa_fao56_simulation as {
    dry_summer_regime: Record<string, string | number>;
    kharif_monsoon_regime: Record<string, string | number>;
  };
  const mendeley = irr.mendeley_iot_crosscheck as Record<string, string | number>;

  return (
    <div className="space-y-8 pb-12">
      <div>
        <h2 className="text-2xl font-bold text-emerald-950">Research & Experimental Evaluation Dashboard</h2>
        <p className="text-sm text-slate-600 mt-1">
          Live artifacts from executed ML benchmarking (N={ml.dataset.rows}, {ml.dataset.num_classes} classes) and FAO-56 + Mamdani FIS verification.
        </p>
      </div>

      {/* Dataset KPI Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: 'Crop Dataset Size', value: `${ml.dataset.rows} rows`, sub: `${ml.dataset.num_classes} balanced classes • 0 missing`, icon: Database },
          { label: 'Selected Best Classifier', value: ml.selected_model, sub: `Train CV Macro-F1: ${(ml.model_comparison[0].cv_macro_f1_mean * 100).toFixed(2)}%`, icon: Award },
          { label: 'Held-Out Test Macro-F1', value: `${(ml.model_comparison[0].test_macro_f1 * 100).toFixed(2)}%`, sub: `${ml.test_errors.length} / ${ml.split.test_size} test misclassifications`, icon: CheckCircle2 },
          { label: 'Fuzzy Rule Coverage', value: `${formal.rule_coverage_pct}%`, sub: `${formal.unique_rules_activated_count} / ${formal.total_defined_rules} Mamdani rules`, icon: Layers },
        ].map((card) => (
          <div key={card.label} className="glass-card rounded-2xl p-5 flex items-start gap-3.5">
            <div className="rounded-xl bg-emerald-100 p-2.5 text-emerald-800">
              <card.icon className="h-5 w-5" />
            </div>
            <div>
              <p className="text-xs font-medium text-slate-500">{card.label}</p>
              <p className="text-xl font-bold text-emerald-950 mt-0.5">{card.value}</p>
              <p className="text-xs text-slate-600 mt-0.5">{card.sub}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Model Comparison Table */}
      <section className="glass-card rounded-3xl p-6 space-y-4">
        <h3 className="text-lg font-bold text-emerald-950">1. Crop Classifier Comparison (5-Fold Stratified CV & Held-Out 20% Test Split)</h3>
        <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white">
          <table className="w-full text-left text-xs">
            <thead className="bg-emerald-950 text-white">
              <tr>
                <th className="px-4 py-3">Model</th>
                <th className="px-4 py-3">5-Fold CV Macro-F1</th>
                <th className="px-4 py-3">Test Accuracy</th>
                <th className="px-4 py-3">Macro Precision</th>
                <th className="px-4 py-3">Macro Recall</th>
                <th className="px-4 py-3">Test Macro-F1</th>
                <th className="px-4 py-3">Latency (ms/sample)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {ml.model_comparison.map((row) => (
                <tr key={row.model} className={row.model === ml.selected_model ? 'bg-emerald-50/70 font-semibold' : ''}>
                  <td className="px-4 py-2.5 text-emerald-950">{row.model}</td>
                  <td className="px-4 py-2.5">{row.cv_macro_f1_mean.toFixed(4)} ± {row.cv_macro_f1_std.toFixed(4)}</td>
                  <td className="px-4 py-2.5">{row.test_accuracy.toFixed(4)}</td>
                  <td className="px-4 py-2.5">{row.test_macro_precision.toFixed(4)}</td>
                  <td className="px-4 py-2.5">{row.test_macro_recall.toFixed(4)}</td>
                  <td className="px-4 py-2.5">{row.test_macro_f1.toFixed(4)}</td>
                  <td className="px-4 py-2.5">{row.inference_ms_per_sample.toFixed(4)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="text-xs text-slate-600">
          Feature Engineering Ablation (Random Forest 5-Fold CV Macro-F1): Raw 7 features = <strong>{ml.feature_engineering_ablation.raw_7_features_rf_cv_f1}</strong> vs. Engineered 10 features = <strong>{ml.feature_engineering_ablation.engineered_10_features_rf_cv_f1}</strong> (raw features retained for parsimony).
        </p>
      </section>

      {/* ML Visualizations */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-card rounded-2xl p-5 space-y-2">
          <h4 className="text-sm font-bold text-emerald-950">Model Benchmark Comparison</h4>
          <img src={artifactUrl(data.figures.ml_model_comparison)} alt="Model comparison" className="w-full rounded-xl border border-slate-100" />
        </div>
        <div className="glass-card rounded-2xl p-5 space-y-2">
          <h4 className="text-sm font-bold text-emerald-950">Global SHAP & Permutation Feature Importance</h4>
          <img src={artifactUrl(data.figures.ml_shap_importance)} alt="SHAP importance" className="w-full rounded-xl border border-slate-100" />
        </div>
        <div className="glass-card rounded-2xl p-5 space-y-2">
          <h4 className="text-sm font-bold text-emerald-950">Held-Out Test Confusion Matrix ({ml.selected_model})</h4>
          <img src={artifactUrl(data.figures.ml_confusion_matrix)} alt="Confusion matrix" className="w-full rounded-xl border border-slate-100" />
        </div>
        <div className="glass-card rounded-2xl p-5 space-y-2">
          <h4 className="text-sm font-bold text-emerald-950">EDA Feature Correlation Matrix</h4>
          <img src={artifactUrl(data.figures.eda_correlation)} alt="EDA correlation" className="w-full rounded-xl border border-slate-100" />
        </div>
      </section>

      {/* Test Error Analysis */}
      <section className="glass-card rounded-3xl p-6 space-y-3">
        <h3 className="text-lg font-bold text-emerald-950">2. Held-Out Test Error Analysis ({ml.test_errors.length} Misclassifications out of {ml.split.test_size})</h3>
        <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
              <tr>
                <th className="px-4 py-2.5">Row Index</th>
                <th className="px-4 py-2.5">True Crop</th>
                <th className="px-4 py-2.5">Predicted Crop</th>
                <th className="px-4 py-2.5">Runner-Up</th>
                <th className="px-4 py-2.5">Prob (Pred / True)</th>
                <th className="px-4 py-2.5">Input Snapshot</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {ml.test_errors.map((err) => (
                <tr key={err.test_row_index}>
                  <td className="px-4 py-2.5">{err.test_row_index}</td>
                  <td className="px-4 py-2.5 capitalize font-semibold">{err.true_crop}</td>
                  <td className="px-4 py-2.5 capitalize text-red-700 font-semibold">{err.predicted_crop}</td>
                  <td className="px-4 py-2.5 capitalize text-emerald-800">{err.runner_up_crop}</td>
                  <td className="px-4 py-2.5">{err.predicted_prob.toFixed(3)} / {err.true_class_prob.toFixed(3)}</td>
                  <td className="px-4 py-2.5 text-slate-600">
                    N={err.features.N}, P={err.features.P}, K={err.features.K}, T={err.features.temperature}°C, RH={err.features.humidity}%, pH={err.features.ph}, Rain={err.features.rainfall}mm
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Fuzzy & FAO-56 Verification Section */}
      <section className="glass-card rounded-3xl p-6 space-y-6">
        <h3 className="text-lg font-bold text-emerald-950 flex items-center gap-2">
          <BookOpen className="h-5 w-5 text-emerald-700" /> 3. Fuzzy Irrigation Verification, NASA POWER Simulation & Mendeley IoT Cross-Check
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          <div className="rounded-2xl border border-slate-200 bg-white p-4 space-y-1.5">
            <p className="font-bold text-emerald-950 text-sm">Formal Fuzzy Verification</p>
            <p>Grid points tested: <strong>{String(formal.grid_points_tested)}</strong></p>
            <p>Rule coverage: <strong>{String(formal.rule_coverage_pct)}% ({String(formal.unique_rules_activated_count)}/27 rules)</strong></p>
            <p>Repeatability: <strong>{String(formal.repeatability_passed)}</strong></p>
            <p>Missing/Invalid Safety: <strong>{String(formal.missing_input_handled_safely && formal.invalid_input_handled_safely)}</strong></p>
            <p>Centroid SM / ETc minor dips: <strong>{String(formal.soil_moisture_monotonicity_violations)} / {String(formal.etc_monotonicity_violations)}</strong></p>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-4 space-y-1.5">
            <p className="font-bold text-emerald-950 text-sm">NASA POWER FAO-56 Simulation (Greater Noida 2024)</p>
            <p><strong>Dry Summer (121d):</strong> ET0={sim.dry_summer_regime.mean_et0_mm_day} mm/d, Rain={sim.dry_summer_regime.total_rainfall_mm} mm, r={sim.dry_summer_regime.urgency_vs_depletion_pearson_r}</p>
            <p><strong>Kharif Monsoon (120d):</strong> ET0={sim.kharif_monsoon_regime.mean_et0_mm_day} mm/d, Rain={sim.kharif_monsoon_regime.total_rainfall_mm} mm, Agreement={sim.kharif_monsoon_regime.binary_trigger_agreement_pct}%</p>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-4 space-y-1.5">
            <p className="font-bold text-emerald-950 text-sm">Mendeley IoT Sensor Cross-Check (N={String(mendeley.total_rows)})</p>
            <p>Motor ON mean FIS urgency: <strong>{String(mendeley.mean_fis_urgency_when_motor_on)} / 100</strong></p>
            <p>Motor OFF mean FIS urgency: <strong>{String(mendeley.mean_fis_urgency_when_motor_off)} / 100</strong></p>
            <p>Threshold-55 Agreement: <strong>{String(mendeley.threshold_55_agreement_pct)}%</strong></p>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="rounded-2xl border border-slate-200 bg-white p-4 space-y-2">
            <h4 className="text-sm font-bold text-emerald-950">Mamdani Membership Functions</h4>
            <img src={artifactUrl(data.figures.fuzzy_membership_functions)} alt="Membership functions" className="w-full rounded-xl" />
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-4 space-y-2">
            <h4 className="text-sm font-bold text-emerald-950">120-Day Summer Maize Water Balance (NASA POWER)</h4>
            <img src={artifactUrl(data.figures.irrigation_nasa_simulation)} alt="NASA simulation" className="w-full rounded-xl" />
          </div>
        </div>
      </section>
    </div>
  );
}
