import { useEffect, useState } from 'react';
import { BarChart3, ClipboardList, Home, Leaf, Sparkles } from 'lucide-react';
import { getMetadata } from './api/client';
import { FarmerInputPage } from './pages/FarmerInputPage';
import { HomePage } from './pages/HomePage';
import { ResearchDashboardPage } from './pages/ResearchDashboardPage';
import { ResultsDashboardPage } from './pages/ResultsDashboardPage';
import type { AssessmentResponse } from './types/api';

type TabKey = 'home' | 'assess' | 'results' | 'research';

export function App() {
  const [tab, setTab] = useState<TabKey>('home');
  const [assessment, setAssessment] = useState<AssessmentResponse | null>(null);
  const [metadata, setMetadata] = useState<{
    supported_crops: string[];
    growth_stages: string[];
    irrigation_methods: Record<string, number>;
    soil_types: Record<string, number>;
    land_area_units: string[];
  } | null>(null);

  useEffect(() => {
    getMetadata().then(setMetadata).catch(() => {});
  }, []);

  const navItems: Array<{ key: TabKey; label: string; icon: typeof Home }> = [
    { key: 'home', label: 'Overview', icon: Home },
    { key: 'assess', label: 'Field Assessment', icon: ClipboardList },
    { key: 'results', label: 'Crop & Irrigation Results', icon: Sparkles },
    { key: 'research', label: 'Research & Models', icon: BarChart3 },
  ];

  return (
    <div className="min-h-screen flex flex-col">
      <header className="sticky top-0 z-30 border-b border-emerald-100 bg-white/90 backdrop-blur">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          <button
            onClick={() => setTab('home')}
            className="flex items-center gap-2.5 text-left cursor-pointer"
          >
            <div className="h-9 w-9 rounded-xl bg-emerald-800 text-white flex items-center justify-center shadow-sm">
              <Leaf className="h-5 w-5" />
            </div>
            <div>
              <span className="font-bold text-emerald-950 text-base tracking-tight block leading-none">SmartAgri AI</span>
              <span className="text-[11px] text-slate-500">Explainable ML & FAO-56 Fuzzy DSS</span>
            </div>
          </button>

          <nav className="flex items-center gap-1 overflow-x-auto">
            {navItems.map((item) => {
              const active = tab === item.key;
              return (
                <button
                  key={item.key}
                  onClick={() => setTab(item.key)}
                  className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs sm:text-sm font-medium transition cursor-pointer whitespace-nowrap ${
                    active
                      ? 'bg-emerald-800 text-white shadow-sm'
                      : 'text-slate-700 hover:bg-emerald-50 hover:text-emerald-900'
                  }`}
                >
                  <item.icon className="h-4 w-4" />
                  {item.label}
                </button>
              );
            })}
          </nav>
        </div>
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 pt-8">
        {tab === 'home' && <HomePage onNavigate={setTab} />}
        {tab === 'assess' && (
          <FarmerInputPage
            metadata={metadata}
            onAssessmentComplete={(res) => {
              setAssessment(res);
              setTab('results');
            }}
          />
        )}
        {tab === 'results' && (
          <ResultsDashboardPage assessment={assessment} onGoAssess={() => setTab('assess')} />
        )}
        {tab === 'research' && <ResearchDashboardPage />}
      </main>

      <footer className="border-t border-emerald-100 bg-white/70 py-5 mt-8">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-slate-500">
          <p>SmartAgri AI • Galgotias University Research Prototype (Advisory Software — Not Automated Pump Control)</p>
          <p>Data Provenance: Kaggle Crop Benchmark • NASA POWER AG • FAO-56 • Mendeley IoT</p>
        </div>
      </footer>
    </div>
  );
}

export default App;
