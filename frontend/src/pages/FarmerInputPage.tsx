import { useState } from 'react';
import { CloudDownload, Info, Loader2, MapPin, Sprout, Sun, Tractor } from 'lucide-react';
import { fetchNasaWeather, runAssessment } from '../api/client';
import type { AssessmentRequest, AssessmentResponse } from '../types/api';

interface FarmerInputPageProps {
  metadata: {
    supported_crops: string[];
    growth_stages: string[];
    irrigation_methods: Record<string, number>;
    soil_types: Record<string, number>;
    land_area_units: string[];
  } | null;
  onAssessmentComplete: (res: AssessmentResponse) => void;
}

const PRESETS: Record<string, { label: string; data: AssessmentRequest }> = {
  greater_noida_rice: {
    label: 'Greater Noida — Kharif Rice Scenario',
    data: {
      location: { country: 'India', state: 'Uttar Pradesh', district: 'Gautam Buddha Nagar', village_or_city: 'Greater Noida', latitude: 28.4744, longitude: 77.5040 },
      soil: { nitrogen: 88, phosphorus: 44, potassium: 42, ph: 6.4, soil_type: 'alluvial', soil_moisture_pct: 32, available_water_capacity_mm_m: 150 },
      weather: { temperature_c: 26.5, t_max_c: 31.2, t_min_c: 22.8, humidity_pct: 82, rainfall_mm: 220, daily_rainfall_mm: 1.5, wind_speed_ms: 2.1, solar_rad_mj_m2_day: 17.5, use_nasa_power_fallback: true },
      agriculture: { land_area: 2.0, land_area_unit: 'hectare', current_crop: 'rice', growth_stage: 'mid_season', irrigation_method: 'flood', water_availability: 'adequate' },
    },
  },
  dry_summer_maize: {
    label: 'Semi-Arid Dry Spell — Summer Maize',
    data: {
      location: { country: 'India', state: 'Maharashtra', district: 'Pune', village_or_city: 'Baramati', latitude: 18.15, longitude: 74.58 },
      soil: { nitrogen: 78, phosphorus: 48, potassium: 22, ph: 6.7, soil_type: 'loam', soil_moisture_pct: 22, available_water_capacity_mm_m: 150 },
      weather: { temperature_c: 34.5, t_max_c: 40.0, t_min_c: 27.5, humidity_pct: 42, rainfall_mm: 75, daily_rainfall_mm: 0.0, wind_speed_ms: 3.1, solar_rad_mj_m2_day: 23.0, use_nasa_power_fallback: false },
      agriculture: { land_area: 1.5, land_area_unit: 'hectare', current_crop: 'maize', growth_stage: 'mid_season', irrigation_method: 'drip', water_availability: 'scarce' },
    },
  },
  ood_extreme: {
    label: 'Out-of-Distribution Safety Test',
    data: {
      location: { country: 'India', state: 'Rajasthan', district: 'Jaisalmer', village_or_city: 'Sam', latitude: 26.9157, longitude: 70.9083 },
      soil: { nitrogen: 220, phosphorus: 8, potassium: 260, ph: 9.2, soil_type: 'sandy', soil_moisture_pct: 12 },
      weather: { temperature_c: 46.0, humidity_pct: 12, rainfall_mm: 10, daily_rainfall_mm: 0, use_nasa_power_fallback: false },
      agriculture: { land_area: 1.0, land_area_unit: 'hectare', growth_stage: 'initial', water_availability: 'scarce' },
    },
  },
};

export function FarmerInputPage({ metadata, onAssessmentComplete }: FarmerInputPageProps) {
  const [form, setForm] = useState<AssessmentRequest>(PRESETS.greater_noida_rice.data);
  const [loading, setLoading] = useState(false);
  const [fetchingNasa, setFetchingNasa] = useState(false);
  const [nasaStatus, setNasaStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const numOrUndef = (val: string): number | undefined => {
    if (val === '' || val === null || val === undefined) return undefined;
    const n = Number(val);
    return Number.isFinite(n) ? n : undefined;
  };

  const handleNasaFetch = async () => {
    const lat = form.location.latitude;
    const lon = form.location.longitude;
    if (lat === undefined || lon === undefined) {
      setError('Enter Latitude and Longitude first to fetch NASA POWER weather.');
      return;
    }
    setError(null);
    setFetchingNasa(true);
    try {
      const w = await fetchNasaWeather(lat, lon);
      if (w.status === 'unavailable') {
        setNasaStatus(w.source);
      } else {
        setForm((prev) => ({
          ...prev,
          weather: {
            ...prev.weather,
            temperature_c: w.temperature_c,
            t_max_c: w.t_max_c,
            t_min_c: w.t_min_c,
            humidity_pct: w.humidity_pct,
            wind_speed_ms: w.wind_speed_ms,
            solar_rad_mj_m2_day: w.solar_rad_mj_m2_day,
            daily_rainfall_mm: w.daily_rainfall_mm,
          },
        }));
        setNasaStatus(`Populated from ${w.source} (Obs date: ${w.observation_date})`);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'NASA POWER lookup failed');
    } finally {
      setFetchingNasa(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await runAssessment(form);
      onAssessmentComplete(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Submission error');
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6 pb-12">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-emerald-950">Field & Farm Assessment Input</h2>
          <p className="text-sm text-slate-600">
            Provide soil nutrients, weather, and crop stage. Optional fields can be left blank—SmartAgri AI reports exactly how missing inputs affect reliability.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {Object.entries(PRESETS).map(([key, p]) => (
            <button
              key={key}
              type="button"
              onClick={() => {
                setForm(p.data);
                setNasaStatus(null);
                setError(null);
              }}
              className="rounded-xl border border-emerald-200 bg-white px-3 py-1.5 text-xs font-medium text-emerald-900 hover:bg-emerald-50 cursor-pointer"
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">{error}</div>
      )}

      {/* 1. Location */}
      <div className="glass-card rounded-2xl p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h3 className="text-base font-bold text-emerald-950 flex items-center gap-2">
            <MapPin className="h-4 w-4 text-emerald-700" /> 1. Location Information
          </h3>
          <button
            type="button"
            onClick={handleNasaFetch}
            disabled={fetchingNasa}
            className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-800 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-60 cursor-pointer"
          >
            {fetchingNasa ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <CloudDownload className="h-3.5 w-3.5" />}
            Auto-Fill Weather from NASA POWER
          </button>
        </div>
        {nasaStatus && (
          <div className="rounded-lg bg-emerald-50 border border-emerald-200 px-3 py-2 text-xs text-emerald-900">{nasaStatus}</div>
        )}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {[
            { label: 'Country', key: 'country', type: 'text', value: form.location.country },
            { label: 'State', key: 'state', type: 'text', value: form.location.state ?? '' },
            { label: 'District', key: 'district', type: 'text', value: form.location.district ?? '' },
            { label: 'Village / City', key: 'village_or_city', type: 'text', value: form.location.village_or_city ?? '' },
          ].map((f) => (
            <label key={f.key} className="block space-y-1">
              <span className="text-xs font-medium text-slate-700">{f.label}</span>
              <input
                type="text"
                value={f.value}
                onChange={(e) => setForm({ ...form, location: { ...form.location, [f.key]: e.target.value } })}
                className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm focus:border-emerald-600 focus:outline-none"
              />
            </label>
          ))}
          <label className="block space-y-1">
            <span className="text-xs font-medium text-slate-700">Latitude (°N, optional for NASA POWER)</span>
            <input
              type="number" step="0.0001" min={-90} max={90}
              value={form.location.latitude ?? ''}
              onChange={(e) => setForm({ ...form, location: { ...form.location, latitude: numOrUndef(e.target.value) } })}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm focus:border-emerald-600 focus:outline-none"
            />
          </label>
          <label className="block space-y-1">
            <span className="text-xs font-medium text-slate-700">Longitude (°E, optional for NASA POWER)</span>
            <input
              type="number" step="0.0001" min={-180} max={180}
              value={form.location.longitude ?? ''}
              onChange={(e) => setForm({ ...form, location: { ...form.location, longitude: numOrUndef(e.target.value) } })}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm focus:border-emerald-600 focus:outline-none"
            />
          </label>
        </div>
      </div>

      {/* 2. Soil Information */}
      <div className="glass-card rounded-2xl p-6 space-y-4">
        <h3 className="text-base font-bold text-emerald-950 flex items-center gap-2">
          <Sprout className="h-4 w-4 text-emerald-700" /> 2. Soil Laboratory & Moisture Information
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            { label: 'Nitrogen N (ratio/index, 0–140 train)', key: 'nitrogen', min: 0, max: 300, step: 1, val: form.soil.nitrogen },
            { label: 'Phosphorus P (ratio/index, 5–145 train)', key: 'phosphorus', min: 0, max: 300, step: 1, val: form.soil.phosphorus },
            { label: 'Potassium K (ratio/index, 5–205 train)', key: 'potassium', min: 0, max: 300, step: 1, val: form.soil.potassium },
            { label: 'Soil pH (3.5–9.9 train)', key: 'ph', min: 2.5, max: 10.5, step: 0.1, val: form.soil.ph },
            { label: 'Relative Soil Moisture (%, 0–100)', key: 'soil_moisture_pct', min: 0, max: 100, step: 1, val: form.soil.soil_moisture_pct },
            { label: 'Available Water Capacity (mm/m, opt.)', key: 'available_water_capacity_mm_m', min: 20, max: 350, step: 5, val: form.soil.available_water_capacity_mm_m },
          ].map((f) => (
            <label key={f.key} className="block space-y-1">
              <span className="text-xs font-medium text-slate-700">{f.label}</span>
              <input
                type="number" min={f.min} max={f.max} step={f.step}
                value={f.val ?? ''}
                placeholder="Optional"
                onChange={(e) => setForm({ ...form, soil: { ...form.soil, [f.key]: numOrUndef(e.target.value) } })}
                className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm focus:border-emerald-600 focus:outline-none"
              />
            </label>
          ))}
          <label className="block space-y-1">
            <span className="text-xs font-medium text-slate-700">Soil Type (optional)</span>
            <select
              value={form.soil.soil_type ?? ''}
              onChange={(e) => setForm({ ...form, soil: { ...form.soil, soil_type: e.target.value || undefined } })}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm focus:border-emerald-600 focus:outline-none"
            >
              <option value="">Unspecified</option>
              {Object.keys(metadata?.soil_types ?? { sandy: 70, loam: 150, clay: 190, alluvial: 150 }).map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>
          </label>
        </div>
        <p className="text-xs text-slate-500 flex items-center gap-1.5">
          <Info className="h-3.5 w-3.5 text-emerald-700 shrink-0" />
          If N, P, K, or pH is omitted, crop ML classification is skipped; if soil moisture is omitted, FAO-56 ETc still runs while fuzzy urgency is withheld.
        </p>
      </div>

      {/* 3. Weather Information */}
      <div className="glass-card rounded-2xl p-6 space-y-4">
        <h3 className="text-base font-bold text-emerald-950 flex items-center gap-2">
          <Sun className="h-4 w-4 text-emerald-700" /> 3. Weather & Meteorological Observations
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            { label: 'Mean Temperature (°C)', key: 'temperature_c', min: -10, max: 55, step: 0.1, val: form.weather.temperature_c },
            { label: 'Max Temperature (°C, opt.)', key: 't_max_c', min: -10, max: 58, step: 0.1, val: form.weather.t_max_c },
            { label: 'Min Temperature (°C, opt.)', key: 't_min_c', min: -15, max: 50, step: 0.1, val: form.weather.t_min_c },
            { label: 'Relative Humidity (%)', key: 'humidity_pct', min: 5, max: 100, step: 0.5, val: form.weather.humidity_pct },
            { label: 'Seasonal Rainfall (mm, for ML)', key: 'rainfall_mm', min: 0, max: 5000, step: 1, val: form.weather.rainfall_mm },
            { label: '24h Daily Rainfall (mm/day, for FIS)', key: 'daily_rainfall_mm', min: 0, max: 500, step: 0.5, val: form.weather.daily_rainfall_mm },
            { label: 'Wind Speed 2m (m/s, opt.)', key: 'wind_speed_ms', min: 0, max: 30, step: 0.1, val: form.weather.wind_speed_ms },
            { label: 'Solar Radiation (MJ/m²/d, opt.)', key: 'solar_rad_mj_m2_day', min: 0, max: 40, step: 0.2, val: form.weather.solar_rad_mj_m2_day },
          ].map((f) => (
            <label key={f.key} className="block space-y-1">
              <span className="text-xs font-medium text-slate-700">{f.label}</span>
              <input
                type="number" min={f.min} max={f.max} step={f.step}
                value={f.val ?? ''}
                placeholder="Optional"
                onChange={(e) => setForm({ ...form, weather: { ...form.weather, [f.key]: numOrUndef(e.target.value) } })}
                className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm focus:border-emerald-600 focus:outline-none"
              />
            </label>
          ))}
        </div>
        <label className="inline-flex items-center gap-2 text-xs text-slate-700 cursor-pointer">
          <input
            type="checkbox"
            checked={form.weather.use_nasa_power_fallback}
            onChange={(e) => setForm({ ...form, weather: { ...form.weather, use_nasa_power_fallback: e.target.checked } })}
            className="rounded border-slate-300 text-emerald-700"
          />
          Use NASA POWER Agroclimatology API as automatic fallback when coordinates are provided and weather fields are missing.
        </label>
      </div>

      {/* 4. Agricultural Information */}
      <div className="glass-card rounded-2xl p-6 space-y-4">
        <h3 className="text-base font-bold text-emerald-950 flex items-center gap-2">
          <Tractor className="h-4 w-4 text-emerald-700" /> 4. Agricultural & Irrigation System Context
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <label className="block space-y-1">
            <span className="text-xs font-medium text-slate-700">Land Area</span>
            <input
              type="number" min={0.01} step={0.1}
              value={form.agriculture.land_area ?? ''}
              onChange={(e) => setForm({ ...form, agriculture: { ...form.agriculture, land_area: numOrUndef(e.target.value) } })}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
            />
          </label>
          <label className="block space-y-1">
            <span className="text-xs font-medium text-slate-700">Area Unit</span>
            <select
              value={form.agriculture.land_area_unit}
              onChange={(e) => setForm({ ...form, agriculture: { ...form.agriculture, land_area_unit: e.target.value } })}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
            >
              {(metadata?.land_area_units ?? ['hectare', 'acre', 'bigha', 'sqm']).map((u) => (
                <option key={u} value={u}>{u}</option>
              ))}
            </select>
          </label>
          <label className="block space-y-1">
            <span className="text-xs font-medium text-slate-700">Current Crop (if planted; else uses ML candidate)</span>
            <select
              value={form.agriculture.current_crop ?? ''}
              onChange={(e) => setForm({ ...form, agriculture: { ...form.agriculture, current_crop: e.target.value || undefined } })}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
            >
              <option value="">None / Pre-planting</option>
              {(metadata?.supported_crops ?? ['rice', 'maize', 'chickpea', 'cotton']).map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </label>
          <label className="block space-y-1">
            <span className="text-xs font-medium text-slate-700">Crop Growth Stage</span>
            <select
              value={form.agriculture.growth_stage}
              onChange={(e) => setForm({ ...form, agriculture: { ...form.agriculture, growth_stage: e.target.value } })}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
            >
              {(metadata?.growth_stages ?? ['initial', 'development', 'mid_season', 'late_season']).map((g) => (
                <option key={g} value={g}>{g.replace('_', ' ')}</option>
              ))}
            </select>
          </label>
          <label className="block space-y-1">
            <span className="text-xs font-medium text-slate-700">Irrigation Method (required for gross volume)</span>
            <select
              value={form.agriculture.irrigation_method ?? ''}
              onChange={(e) => setForm({ ...form, agriculture: { ...form.agriculture, irrigation_method: e.target.value || undefined } })}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
            >
              <option value="">Unspecified (omit gross depth)</option>
              {Object.entries(metadata?.irrigation_methods ?? { drip: 0.9, sprinkler: 0.75, furrow: 0.6, flood: 0.5 }).map(([m, eff]) => (
                <option key={m} value={m}>{m} (eff {(eff * 100).toFixed(0)}%)</option>
              ))}
            </select>
          </label>
          <label className="block space-y-1">
            <span className="text-xs font-medium text-slate-700">Intended Planting Date (opt.)</span>
            <input
              type="date"
              value={form.agriculture.intended_planting_date ?? ''}
              onChange={(e) => setForm({ ...form, agriculture: { ...form.agriculture, intended_planting_date: e.target.value || undefined } })}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
            />
          </label>
          <label className="block space-y-1">
            <span className="text-xs font-medium text-slate-700">Water Availability</span>
            <select
              value={form.agriculture.water_availability ?? 'moderate'}
              onChange={(e) => setForm({ ...form, agriculture: { ...form.agriculture, water_availability: e.target.value } })}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm"
            >
              <option value="abundant">Abundant</option>
              <option value="moderate">Moderate</option>
              <option value="scarce">Scarce / Deficit</option>
            </select>
          </label>
        </div>
      </div>

      <div className="flex justify-end">
        <button
          type="submit"
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-2xl bg-emerald-800 px-7 py-3.5 text-sm font-semibold text-white shadow-lg transition hover:bg-emerald-700 disabled:opacity-60 cursor-pointer"
        >
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sprout className="h-4 w-4" />}
          {loading ? 'Running ML + FAO-56 + Fuzzy Analysis...' : 'Generate Crop & Irrigation Advisory'}
        </button>
      </div>
    </form>
  );
}
