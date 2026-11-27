export interface LocationInput {
  country: string;
  state?: string;
  district?: string;
  village_or_city?: string;
  latitude?: number;
  longitude?: number;
}

export interface SoilInput {
  nitrogen?: number;
  phosphorus?: number;
  potassium?: number;
  ph?: number;
  soil_type?: string;
  soil_moisture_pct?: number;
  available_water_capacity_mm_m?: number;
}

export interface WeatherInput {
  temperature_c?: number;
  t_max_c?: number;
  t_min_c?: number;
  humidity_pct?: number;
  rainfall_mm?: number;
  daily_rainfall_mm?: number;
  wind_speed_ms?: number;
  solar_rad_mj_m2_day?: number;
  forecast_rainfall_3d_mm?: number;
  use_nasa_power_fallback: boolean;
}

export interface AgriculturalInput {
  land_area?: number;
  land_area_unit: string;
  current_crop?: string;
  intended_planting_date?: string;
  growth_stage: string;
  irrigation_method?: string;
  water_availability?: string;
}

export interface AssessmentRequest {
  location: LocationInput;
  soil: SoilInput;
  weather: WeatherInput;
  agriculture: AgriculturalInput;
}

export interface ShapDriver {
  feature: string;
  input_value: number;
  shap_contribution: number;
  direction: 'supports' | 'opposes';
}

export interface CropAlternative {
  crop: string;
  model_probability: number;
  training_profile: Record<string, { mean: number; min: number; max: number }>;
}

export interface CropRecommendationResult {
  status: string;
  message?: string;
  missing_inputs?: string[];
  model_used?: string;
  recommended_crop?: string;
  model_probability?: number;
  alternatives?: CropAlternative[];
  recommended_crop_training_profile?: Record<string, { mean: number; min: number; max: number }>;
  feature_drivers_shap?: ShapDriver[];
  ood_check?: {
    is_out_of_distribution: boolean;
    mahalanobis_distance: number;
    mahalanobis_p99_threshold: number;
    warnings: string[];
  };
  cautions: string[];
}

export interface ActivatedFuzzyRule {
  rule_id: string;
  firing_strength: number;
  if_clause: string;
  then_clause: string;
  consequent: string;
}

export interface IrrigationAssessmentResult {
  status: string;
  crop_used_for_kc?: string;
  fao56?: {
    et0_mm_day?: number;
    et0_method?: string;
    kc?: number;
    crop_stage?: string;
    etc_mm_day?: number;
    effective_rainfall_mm_day?: number;
    net_irrigation_req_mm_day?: number;
    gross_irrigation_mm_day?: number | null;
    gross_irrigation_liters_per_ha?: number | null;
    irrigation_efficiency?: number | null;
    missing_for_gross?: string[];
    notes: string[];
  };
  fuzzy?: {
    status: string;
    missing_inputs: string[];
    urgency_score: number | null;
    urgency_category: string;
    recommended_timing: string;
    activated_rules: ActivatedFuzzyRule[];
    total_rules_fired?: number;
    memberships: Record<string, Record<string, number>>;
    out_of_range_warnings: string[];
  };
  weather_history_7d?: Array<Record<string, number | string>>;
}

export interface AssessmentResponse {
  assessment_id?: number;
  generated_at: string;
  inputs: AssessmentRequest;
  resolved_weather: {
    temperature_c?: number;
    t_max_c?: number;
    t_min_c?: number;
    humidity_pct?: number;
    wind_speed_ms?: number;
    solar_rad_mj_m2_day?: number;
    daily_rainfall_mm?: number;
    seasonal_rainfall_mm?: number;
    weather_source: string;
  };
  crop_recommendation: CropRecommendationResult;
  irrigation_assessment: IrrigationAssessmentResult;
  reliability_warnings: string[];
}

export interface ResearchSummary {
  ml_experiments: {
    dataset: {
      rows: number;
      features: string[];
      num_classes: number;
      duplicate_rows: number;
      missing_values: Record<string, number>;
      iqr_outlier_counts: Record<string, number>;
      summary_stats: Record<string, Record<string, number>>;
    };
    split: { train_size: number; test_size: number; cv_folds: number; random_seed: number };
    selected_model: string;
    shap_model: string;
    model_comparison: Array<{
      model: string;
      best_params: Record<string, unknown>;
      cv_macro_f1_mean: number;
      cv_macro_f1_std: number;
      test_accuracy: number;
      test_macro_precision: number;
      test_macro_recall: number;
      test_macro_f1: number;
      test_weighted_f1: number;
      tuning_time_s: number;
      inference_ms_per_sample: number;
    }>;
    feature_engineering_ablation: {
      raw_7_features_rf_cv_f1: number;
      engineered_10_features_rf_cv_f1: number;
      engineered_features_added: string[];
    };
    shap_importance: Array<{ feature: string; mean_abs_shap: number }>;
    permutation_importance: Array<{ feature: string; importance_mean: number; importance_std: number }>;
    test_errors: Array<{
      test_row_index: number;
      true_crop: string;
      predicted_crop: string;
      predicted_prob: number;
      true_class_prob: number;
      runner_up_crop: string;
      features: Record<string, number>;
    }>;
    confusion_matrix_best: { labels: string[]; matrix: number[][] };
  };
  irrigation_experiments: {
    fis_definition: {
      method: string;
      and_operator: string;
      aggregation: string;
      defuzzification: string;
      rules: Array<{ rule_id: string; soil_moisture: string; effective_rainfall: string; etc_demand: string; urgency: string }>;
    };
    formal_verification: Record<string, unknown>;
    nasa_fao56_simulation: Record<string, unknown>;
    mendeley_iot_crosscheck: Record<string, unknown>;
    test_cases: Array<Record<string, unknown>>;
  };
  figures: Record<string, string>;
}
