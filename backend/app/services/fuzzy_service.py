"""
Mamdani Fuzzy Inference System (FIS) for Irrigation Urgency Decision Support.

Pure-NumPy implementation mathematically identical to scikit-fuzzy Mamdani inference:
- Input universes & membership functions (soil_moisture %, effective_rainfall mm/day, etc_demand mm/day)
- Output universe & membership functions (irrigation_urgency 0..100)
- Complete 27-rule (3 x 3 x 3) monotonic Mamdani rule base (min implication, max aggregation, centroid)
- Explicit rule-firing strength inspection and missing-input safety guards
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import numpy as np


@dataclass(frozen=True)
class FuzzyRuleSpec:
    rule_id: str
    soil_moisture: str
    effective_rainfall: str
    etc_demand: str
    urgency: str


class _MFContainer:
    """Compatibility wrapper exposing .mf attribute for verify_fuzzy.py plotting."""

    def __init__(self, terms: Dict[str, np.ndarray]) -> None:
        self._terms = {k: type("Term", (), {"mf": v})() for k, v in terms.items()}

    def __getitem__(self, key: str):
        return self._terms[key]


def _trimf(x: np.ndarray, abc: List[float]) -> np.ndarray:
    a, b, c = abc
    y = np.zeros_like(x, dtype=np.float64)
    if b > a:
        idx = (x >= a) & (x <= b)
        y[idx] = (x[idx] - a) / (b - a)
    if c > b:
        idx = (x >= b) & (x <= c)
        y[idx] = np.maximum(y[idx], (c - x[idx]) / (c - b))
    y[x == b] = 1.0
    return np.clip(y, 0.0, 1.0)


def _trapmf(x: np.ndarray, abcd: List[float]) -> np.ndarray:
    a, b, c, d = abcd
    y = np.zeros_like(x, dtype=np.float64)
    if b > a:
        idx = (x >= a) & (x < b)
        y[idx] = (x[idx] - a) / (b - a)
    y[(x >= b) & (x <= c)] = 1.0
    if d > c:
        idx = (x > c) & (x <= d)
        y[idx] = (d - x[idx]) / (d - c)
    return np.clip(y, 0.0, 1.0)


# Complete 27-rule monotonic Mamdani rule base (3 x 3 x 3)
RULE_SPECS: List[FuzzyRuleSpec] = [
    # Soil Moisture = High (Adequate/Wet)
    FuzzyRuleSpec("R01", "High", "High", "Low", "Very_Low"),
    FuzzyRuleSpec("R02", "High", "High", "Medium", "Very_Low"),
    FuzzyRuleSpec("R03", "High", "High", "High", "Very_Low"),
    FuzzyRuleSpec("R04", "High", "Medium", "Low", "Very_Low"),
    FuzzyRuleSpec("R05", "High", "Medium", "Medium", "Very_Low"),
    FuzzyRuleSpec("R06", "High", "Medium", "High", "Low"),
    FuzzyRuleSpec("R07", "High", "Low", "Low", "Very_Low"),
    FuzzyRuleSpec("R08", "High", "Low", "Medium", "Low"),
    FuzzyRuleSpec("R09", "High", "Low", "High", "Moderate"),
    # Soil Moisture = Medium (Moderate)
    FuzzyRuleSpec("R10", "Medium", "High", "Low", "Very_Low"),
    FuzzyRuleSpec("R11", "Medium", "High", "Medium", "Low"),
    FuzzyRuleSpec("R12", "Medium", "High", "High", "Low"),
    FuzzyRuleSpec("R13", "Medium", "Medium", "Low", "Low"),
    FuzzyRuleSpec("R14", "Medium", "Medium", "Medium", "Moderate"),
    FuzzyRuleSpec("R15", "Medium", "Medium", "High", "High"),
    FuzzyRuleSpec("R16", "Medium", "Low", "Low", "Moderate"),
    FuzzyRuleSpec("R17", "Medium", "Low", "Medium", "High"),
    FuzzyRuleSpec("R18", "Medium", "Low", "High", "High"),
    # Soil Moisture = Low (Dry/Stress)
    FuzzyRuleSpec("R19", "Low", "High", "Low", "Low"),
    FuzzyRuleSpec("R20", "Low", "High", "Medium", "Moderate"),
    FuzzyRuleSpec("R21", "Low", "High", "High", "High"),
    FuzzyRuleSpec("R22", "Low", "Medium", "Low", "Moderate"),
    FuzzyRuleSpec("R23", "Low", "Medium", "Medium", "High"),
    FuzzyRuleSpec("R24", "Low", "Medium", "High", "Critical"),
    FuzzyRuleSpec("R25", "Low", "Low", "Low", "High"),
    FuzzyRuleSpec("R26", "Low", "Low", "Medium", "Critical"),
    FuzzyRuleSpec("R27", "Low", "Low", "High", "Critical"),
]


class MamdaniIrrigationFIS:
    """Thread-safe pure-NumPy Mamdani Fuzzy Inference System for Irrigation Urgency."""

    def __init__(self) -> None:
        self.u_sm = np.linspace(0.0, 100.0, 201)
        self.u_rain = np.linspace(0.0, 30.0, 151)
        self.u_etc = np.linspace(0.0, 12.0, 121)
        self.u_urg = np.linspace(0.0, 100.0, 201)

        self._sm_mfs = {
            "Low": _trapmf(self.u_sm, [0.0, 0.0, 20.0, 45.0]),
            "Medium": _trimf(self.u_sm, [25.0, 50.0, 75.0]),
            "High": _trapmf(self.u_sm, [55.0, 80.0, 100.0, 100.0]),
        }
        self._rain_mfs = {
            "Low": _trapmf(self.u_rain, [0.0, 0.0, 4.0, 12.0]),
            "Medium": _trimf(self.u_rain, [6.0, 14.0, 22.0]),
            "High": _trapmf(self.u_rain, [16.0, 24.0, 30.0, 30.0]),
        }
        self._etc_mfs = {
            "Low": _trapmf(self.u_etc, [0.0, 0.0, 2.0, 5.0]),
            "Medium": _trimf(self.u_etc, [3.0, 6.0, 9.0]),
            "High": _trapmf(self.u_etc, [7.0, 10.0, 12.0, 12.0]),
        }
        self._urg_mfs = {
            "Very_Low": _trimf(self.u_urg, [0.0, 0.0, 25.0]),
            "Low": _trimf(self.u_urg, [0.0, 25.0, 50.0]),
            "Moderate": _trimf(self.u_urg, [25.0, 50.0, 75.0]),
            "High": _trimf(self.u_urg, [50.0, 75.0, 100.0]),
            "Critical": _trimf(self.u_urg, [75.0, 100.0, 100.0]),
        }

        # Compatibility attributes for verification plotting scripts
        self.soil_moisture = _MFContainer(self._sm_mfs)
        self.effective_rainfall = _MFContainer(self._rain_mfs)
        self.etc_demand = _MFContainer(self._etc_mfs)
        self.urgency = _MFContainer(self._urg_mfs)
        self.rules = RULE_SPECS

    def _memberships(self, sm: float, rain: float, etc: float) -> Dict[str, Dict[str, float]]:
        return {
            "soil_moisture": {k: float(np.interp(sm, self.u_sm, mf)) for k, mf in self._sm_mfs.items()},
            "effective_rainfall": {k: float(np.interp(rain, self.u_rain, mf)) for k, mf in self._rain_mfs.items()},
            "etc_demand": {k: float(np.interp(etc, self.u_etc, mf)) for k, mf in self._etc_mfs.items()},
        }

    def evaluate(
        self,
        soil_moisture_pct: Optional[float],
        effective_rainfall_mm: Optional[float],
        etc_demand_mm_day: Optional[float],
    ) -> Dict[str, object]:
        """
        Evaluate irrigation urgency via Mamdani inference.
        Refuses to emit a numeric score if essential inputs are missing or physically invalid.
        """
        missing = []
        if soil_moisture_pct is None:
            missing.append("soil_moisture_pct")
        if effective_rainfall_mm is None:
            missing.append("effective_rainfall_mm")
        if etc_demand_mm_day is None:
            missing.append("etc_demand_mm_day")

        if missing:
            return {
                "status": "insufficient_data",
                "missing_inputs": missing,
                "urgency_score": None,
                "urgency_category": "Insufficient Data",
                "recommended_timing": "Provide soil moisture and weather inputs before scheduling irrigation.",
                "activated_rules": [],
                "memberships": {},
                "out_of_range_warnings": [],
            }

        if not (0.0 <= soil_moisture_pct <= 100.0):
            return {
                "status": "invalid_input",
                "missing_inputs": [],
                "error": f"soil_moisture_pct={soil_moisture_pct} outside physical bounds [0, 100].",
                "urgency_score": None,
                "urgency_category": "Invalid Sensor Input",
                "recommended_timing": "Check soil moisture sensor calibration.",
                "activated_rules": [],
                "memberships": {},
                "out_of_range_warnings": ["soil_moisture_pct outside [0, 100]"],
            }

        warnings = []
        sm = float(np.clip(soil_moisture_pct, 0.0, 100.0))
        rain = float(effective_rainfall_mm)
        if rain < 0.0:
            return {
                "status": "invalid_input",
                "missing_inputs": [],
                "error": f"effective_rainfall_mm={rain} cannot be negative.",
                "urgency_score": None,
                "urgency_category": "Invalid Input",
                "recommended_timing": "Verify rainfall measurement.",
                "activated_rules": [],
                "memberships": {},
                "out_of_range_warnings": ["Negative rainfall"],
            }
        if rain > 30.0:
            warnings.append(f"Effective rainfall ({rain:.1f} mm/day) clipped to FIS upper bound 30.0 mm/day.")
            rain = 30.0

        etc = float(etc_demand_mm_day)
        if etc < 0.0:
            return {
                "status": "invalid_input",
                "missing_inputs": [],
                "error": f"etc_demand_mm_day={etc} cannot be negative.",
                "urgency_score": None,
                "urgency_category": "Invalid Input",
                "recommended_timing": "Verify weather parameters.",
                "activated_rules": [],
                "memberships": {},
                "out_of_range_warnings": ["Negative ETc"],
            }
        if etc > 12.0:
            warnings.append(f"Crop ETc ({etc:.2f} mm/day) clipped to FIS upper bound 12.0 mm/day.")
            etc = 12.0

        mems = self._memberships(sm, rain, etc)
        aggregated = np.zeros_like(self.u_urg, dtype=np.float64)
        activated = []

        for r in RULE_SPECS:
            strength = min(
                mems["soil_moisture"][r.soil_moisture],
                mems["effective_rainfall"][r.effective_rainfall],
                mems["etc_demand"][r.etc_demand],
            )
            if strength > 0.0:
                clipped = np.minimum(strength, self._urg_mfs[r.urgency])
                aggregated = np.maximum(aggregated, clipped)
            if strength > 1e-4:
                activated.append({
                    "rule_id": r.rule_id,
                    "firing_strength": round(strength, 4),
                    "if_clause": f"Soil Moisture is {r.soil_moisture} AND Effective Rainfall is {r.effective_rainfall} AND Crop Demand (ETc) is {r.etc_demand}",
                    "then_clause": f"Irrigation Urgency is {r.urgency.replace('_', ' ')}",
                    "consequent": r.urgency,
                })

        activated.sort(key=lambda x: x["firing_strength"], reverse=True)
        area = float(np.trapezoid(aggregated, self.u_urg)) if hasattr(np, "trapezoid") else float(np.trapz(aggregated, self.u_urg))
        if area <= 1e-12:
            score = 50.0
        else:
            moment = float(np.trapezoid(self.u_urg * aggregated, self.u_urg)) if hasattr(np, "trapezoid") else float(np.trapz(self.u_urg * aggregated, self.u_urg))
            score = round(moment / area, 2)

        category, timing = self._interpret_score(score)
        return {
            "status": "ok",
            "missing_inputs": [],
            "urgency_score": score,
            "urgency_category": category,
            "recommended_timing": timing,
            "activated_rules": activated,
            "total_rules_fired": len(activated),
            "memberships": {
                k: {lk: round(lv, 4) for lk, lv in v.items()} for k, v in mems.items()
            },
            "out_of_range_warnings": warnings,
        }

    @staticmethod
    def _interpret_score(score: float) -> Tuple[str, str]:
        if score < 24.0:
            return "Very Low", "No irrigation needed today; re-evaluate in 48–72 hours."
        if score < 44.0:
            return "Low", "Monitor soil moisture; irrigation likely not needed for 24–48 hours."
        if score < 66.0:
            return "Moderate", "Schedule irrigation within the next 24 hours (prefer early morning or dusk)."
        if score < 84.0:
            return "High", "Irrigate today to prevent mild crop water stress."
        return "Critical", "Immediate irrigation recommended; soil moisture and atmospheric demand indicate high stress risk."

    def export_definition(self) -> Dict[str, object]:
        """Export membership definitions and rule base for UI/paper reproducibility."""
        return {
            "method": "Mamdani",
            "and_operator": "min",
            "aggregation": "max",
            "defuzzification": "centroid",
            "inputs": {
                "soil_moisture": {
                    "unit": "%",
                    "range": [0, 100],
                    "sets": {
                        "Low": {"type": "trapmf", "params": [0, 0, 20, 45]},
                        "Medium": {"type": "trimf", "params": [25, 50, 75]},
                        "High": {"type": "trapmf", "params": [55, 80, 100, 100]},
                    },
                },
                "effective_rainfall": {
                    "unit": "mm/day",
                    "range": [0, 30],
                    "sets": {
                        "Low": {"type": "trapmf", "params": [0, 0, 4, 12]},
                        "Medium": {"type": "trimf", "params": [6, 14, 22]},
                        "High": {"type": "trapmf", "params": [16, 24, 30, 30]},
                    },
                },
                "etc_demand": {
                    "unit": "mm/day",
                    "range": [0, 12],
                    "sets": {
                        "Low": {"type": "trapmf", "params": [0, 0, 2.0, 5.0]},
                        "Medium": {"type": "trimf", "params": [3.0, 6.0, 9.0]},
                        "High": {"type": "trapmf", "params": [7.0, 10.0, 12.0, 12.0]},
                    },
                },
            },
            "output": {
                "irrigation_urgency": {
                    "unit": "score (0-100)",
                    "range": [0, 100],
                    "sets": {
                        "Very_Low": {"type": "trimf", "params": [0, 0, 25]},
                        "Low": {"type": "trimf", "params": [0, 25, 50]},
                        "Moderate": {"type": "trimf", "params": [25, 50, 75]},
                        "High": {"type": "trimf", "params": [50, 75, 100]},
                        "Critical": {"type": "trimf", "params": [75, 100, 100]},
                    },
                }
            },
            "rules": [r.__dict__ for r in RULE_SPECS],
        }
