import type { AssessmentRequest, AssessmentResponse, ResearchSummary } from '../types/api';

const BASE = import.meta.env.VITE_API_BASE_URL || '';

export async function getMetadata(): Promise<{
  supported_crops: string[];
  growth_stages: string[];
  irrigation_methods: Record<string, number>;
  soil_types: Record<string, number>;
  land_area_units: string[];
}> {
  const res = await fetch(`${BASE}/api/metadata`);
  if (!res.ok) throw new Error('Failed to load metadata');
  return res.json();
}

export async function fetchNasaWeather(latitude: number, longitude: number) {
  const res = await fetch(`${BASE}/api/weather/nasa-power?latitude=${latitude}&longitude=${longitude}`);
  if (!res.ok) throw new Error('Failed to fetch NASA POWER weather');
  return res.json();
}

export async function runAssessment(payload: AssessmentRequest): Promise<AssessmentResponse> {
  const res = await fetch(`${BASE}/api/assess`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail ? JSON.stringify(err.detail) : 'Assessment request failed');
  }
  return res.json();
}

export async function downloadPdfReport(assessment: AssessmentResponse): Promise<void> {
  const res = await fetch(`${BASE}/api/report/pdf`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(assessment),
  });
  if (!res.ok) throw new Error('PDF generation failed');
  const blob = await res.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `SmartAgri_AI_Report_${assessment.assessment_id ?? 'assessment'}.pdf`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}

export async function getResearchSummary(): Promise<ResearchSummary> {
  const res = await fetch(`${BASE}/api/research/summary`);
  if (!res.ok) throw new Error('Failed to load research summary');
  return res.json();
}

export function artifactUrl(path: string): string {
  return `${BASE}${path}`;
}
