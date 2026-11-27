import { ArrowRight, BarChart3, CheckCircle2, CloudRain, Cpu, Droplets, FileText, ShieldCheck, Sprout } from 'lucide-react';

interface HomePageProps {
  onNavigate: (tab: 'home' | 'assess' | 'results' | 'research') => void;
}

export function HomePage({ onNavigate }: HomePageProps) {
  return (
    <div className="space-y-12 pb-12">
      {/* Hero Section */}
      <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-[#143625] via-[#1b4332] to-[#2d6a4f] p-8 md:p-12 text-white shadow-xl">
        <div className="max-w-3xl space-y-5">
          <div className="inline-flex items-center gap-2 rounded-full bg-white/10 px-3.5 py-1 text-xs font-medium tracking-wide text-emerald-100 backdrop-blur">
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-300" />
            Explainable ML + FAO-56 Penman-Monteith + Mamdani Fuzzy Logic
          </div>
          <h1 className="text-3xl md:text-5xl font-bold leading-tight">
            SmartAgri AI — Intelligent Crop Recommendation & Precision Irrigation
          </h1>
          <p className="text-base md:text-lg text-emerald-100/90 leading-relaxed">
            A modular, provenance-aware agricultural decision-support platform pairing{' '}
            <strong className="text-white">SHAP-explained supervised Machine Learning</strong> for crop suitability with{' '}
            <strong className="text-white">FAO-56 evapotranspiration physics</strong> and an inspectable{' '}
            <strong className="text-white">27-rule Mamdani Fuzzy Inference System</strong>.
          </p>
          <div className="flex flex-wrap gap-3 pt-2">
            <button
              onClick={() => onNavigate('assess')}
              className="inline-flex items-center gap-2 rounded-xl bg-emerald-400 px-5 py-3 text-sm font-semibold text-emerald-950 shadow-md transition hover:bg-emerald-300 cursor-pointer"
            >
              Launch Field Assessment <ArrowRight className="h-4 w-4" />
            </button>
            <button
              onClick={() => onNavigate('research')}
              className="inline-flex items-center gap-2 rounded-xl border border-white/25 bg-white/10 px-5 py-3 text-sm font-semibold text-white transition hover:bg-white/20 cursor-pointer"
            >
              <BarChart3 className="h-4 w-4" /> Explore Research & Model Metrics
            </button>
          </div>
        </div>
      </section>

      {/* Architecture Highlight Strip */}
      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: 'Crop ML Benchmark', value: '22 Crops', sub: '6 Classifiers Evaluated (N=2,200)', icon: Sprout },
          { label: 'Physical Basis', value: 'FAO-56 PM', sub: 'ETc = Kc × ET0 + Effective Rain', icon: CloudRain },
          { label: 'Fuzzy Rule Base', value: '27 Rules', sub: '100% Space Coverage & Inspected Firing', icon: Droplets },
          { label: 'Live Telemetry Fallback', value: 'NASA POWER', sub: 'Global Agroclimatology Daily API', icon: Cpu },
        ].map((stat) => (
          <div key={stat.label} className="glass-card rounded-2xl p-5 flex items-start gap-4">
            <div className="rounded-xl bg-emerald-100 p-2.5 text-emerald-800">
              <stat.icon className="h-5 w-5" />
            </div>
            <div>
              <p className="text-xs font-medium uppercase tracking-wider text-slate-500">{stat.label}</p>
              <p className="text-2xl font-bold text-emerald-950 mt-0.5">{stat.value}</p>
              <p className="text-xs text-slate-600 mt-1">{stat.sub}</p>
            </div>
          </div>
        ))}
      </section>

      {/* How the Modular System Works */}
      <section className="space-y-5">
        <div className="max-w-2xl">
          <h2 className="text-2xl font-bold text-emerald-950">Modular Two-Branch Decision Architecture</h2>
          <p className="text-sm text-slate-600 mt-1">
            Unlike monolithic black-box tools, SmartAgri AI keeps crop classification and irrigation scheduling strictly separated with explicit data provenance.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="glass-card rounded-2xl p-6 space-y-3">
            <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-800 font-bold">1</div>
            <h3 className="text-lg font-bold text-emerald-950">Validated Input & NASA POWER Layer</h3>
            <p className="text-sm text-slate-600 leading-relaxed">
              Accepts soil nutrients (N, P, K, pH), moisture, weather, and crop stage. Missing meteorology automatically falls back to NASA POWER Agroclimatology API with explicit provenance badges.
            </p>
          </div>

          <div className="glass-card rounded-2xl p-6 space-y-3">
            <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-800 font-bold">2</div>
            <h3 className="text-lg font-bold text-emerald-950">Explainable Crop Classifier + OOD Guard</h3>
            <p className="text-sm text-slate-600 leading-relaxed">
              Predicts primary and alternative candidate crops, explains every decision locally via SHAP attributions, and flags out-of-distribution inputs via Mahalanobis distance and training percentiles.
            </p>
          </div>

          <div className="glass-card rounded-2xl p-6 space-y-3">
            <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-800 font-bold">3</div>
            <h3 className="text-lg font-bold text-emerald-950">FAO-56 + Mamdani Fuzzy Irrigation</h3>
            <p className="text-sm text-slate-600 leading-relaxed">
              Computes reference ET0 and stage-adjusted ETc, combines them with soil moisture and effective rainfall in a 27-rule Mamdani FIS, and cleanly separates urgency from net/gross water depth.
            </p>
          </div>
        </div>
      </section>

      {/* Supported Parameters & Scientific Guardrails */}
      <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-card rounded-2xl p-6 space-y-4">
          <h3 className="text-lg font-bold text-emerald-950 flex items-center gap-2">
            <Sprout className="h-5 w-5 text-emerald-700" /> Supported Agricultural Parameters
          </h3>
          <div className="grid grid-cols-2 gap-3 text-sm">
            {[
              ['Soil Macronutrients', 'Nitrogen (N), Phosphorus (P), Potassium (K)'],
              ['Soil Chemistry & Water', 'pH, Relative Soil Moisture (%), Texture / TAW'],
              ['Meteorology & Radiation', 'Temp (Mean/Max/Min), RH%, Rainfall, Wind, Solar'],
              ['Agronomic Context', '22 Crops, 4 Growth Stages, Irrigation Efficiency'],
            ].map(([k, v]) => (
              <div key={k} className="rounded-xl bg-emerald-50/60 p-3 border border-emerald-100">
                <p className="font-semibold text-emerald-950 text-xs">{k}</p>
                <p className="text-slate-600 text-xs mt-1">{v}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-card rounded-2xl p-6 space-y-4">
          <h3 className="text-lg font-bold text-emerald-950 flex items-center gap-2">
            <FileText className="h-5 w-5 text-emerald-700" /> Scientific Transparency Commitments
          </h3>
          <ul className="space-y-2.5 text-sm text-slate-700">
            {[
              'Distinguishes ML class probabilities from real-world yield or profit guarantees.',
              'Refuses to fabricate irrigation litres/minutes when method efficiency or moisture is missing.',
              'Reports every model metric on a genuinely held-out stratified 20% test split.',
              'Generates downloadable PDF reports documenting inputs, rules fired, and limitations.',
            ].map((item) => (
              <li key={item} className="flex items-start gap-2.5">
                <CheckCircle2 className="h-4 w-4 text-emerald-700 shrink-0 mt-0.5" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>
      </section>
    </div>
  );
}
