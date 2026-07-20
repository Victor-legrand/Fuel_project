/** Types partagés — miroir des schémas Pydantic du backend. */

export type Sport = 'running' | 'trail' | 'cycling' | 'gravel' | 'triathlon';
export type Level = 'beginner' | 'intermediate' | 'advanced' | 'elite';
export type Goal = 'performance' | 'ultra' | 'marathon' | 'trail' | 'cycling' | 'maintenance';
export type DigestiveTolerance = 'low' | 'medium' | 'good' | 'very_good';
export type NutritionPreference = 'gels' | 'drink' | 'bars' | 'mixed';
export type Intensity = 'easy' | 'moderate' | 'race' | 'competition';
export type ActivityGoal = 'training' | 'long_run' | 'race' | 'nutrition_test';
export type ActivityStatus = 'planned' | 'in_progress' | 'completed';
export type FuelingEventStatus = 'planned' | 'taken' | 'delayed' | 'skipped';
export type GIDistress = 'none' | 'light' | 'moderate' | 'severe';

export interface Profile {
  age: number | null;
  sex: string | null;
  weight_kg: number | null;
  height_cm: number | null;
  main_sport: Sport;
  level: Level;
  weekly_hours: number | null;
  goal: Goal;
  digestive_tolerance: DigestiveTolerance;
  nutrition_preference: NutritionPreference;
  preferred_brands: string[];
  used_products: string[];
}

export interface Me {
  id: number;
  email: string;
  profile: Profile | null;
}

export interface Product {
  id: number;
  name: string;
  brand: string;
  type: 'gel' | 'drink' | 'bar' | 'puree' | 'real_food';
  carbs_g: number;
  caffeine_mg: number;
  sodium_mg: number;
  water_ml_recommended: number;
  texture: string | null;
  tags: string[];
  created_by_user_id?: number | null; // non nul = produit perso
}

export interface Activity {
  id: number;
  sport: Sport;
  planned_duration_min: number;
  planned_distance_km: number | null;
  elevation_gain_m: number | null;
  intensity: Intensity;
  temperature_c: number | null;
  humidity_pct: number | null;
  start_time: string | null;
  goal: ActivityGoal;
  has_aid_stations: boolean;
  status: ActivityStatus;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
  source: 'manual' | 'strava' | 'gpx';
  external_id: string | null;
}

export interface ActivitySummary {
  planned_carbs_per_hour: number | null;
  planned_total_carbs: number | null;
  planned_events: number;
  actual_total_carbs: number;
  actual_carbs_per_hour: number | null;
  duration_min: number;
  events_taken: number;
  events_skipped: number;
  events_delayed: number;
  manual_intakes: number;
  adherence_pct: number | null;
  verdict: string;
}

export interface FuelingEvent {
  id: number;
  minute: number;
  product_id: number | null;
  product_name: string;
  carbs_g: number;
  caffeine_mg: number;
  instruction: string;
  reason: string;
  status: FuelingEventStatus;
  actual_minute: number | null;
}

export interface FuelingPlan {
  id: number;
  carbs_per_hour: number;
  total_carbs: number;
  hydration_note: string;
  sodium_note: string;
  explanation: string;
  warnings: string[];
  events: FuelingEvent[];
  summary: {
    total_carbs: number;
    avg_carbs_per_hour: number;
    gel_count: number;
    products_to_carry: Record<string, number>;
  };
}

export interface DigestiveProfile {
  carb_tolerance_score: number;
  max_well_tolerated_carbs_per_hour: number | null;
  recommended_next_carbs_per_hour: number | null;
  tolerated_products: string[];
  problematic_products: string[];
  advice: string;
  activities_analyzed: number;
  updated_at: string;
}

export interface IntegrationStatus {
  provider: string;
  status: string;
  display_name: string;
  available_in_mvp: boolean;
  note: string;
}
