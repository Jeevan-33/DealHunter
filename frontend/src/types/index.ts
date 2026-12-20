export type SpecValue = string | number | boolean;

export interface User { id: number; email: string; created_at: string }

export interface Requirements {
  category: string | null;
  budget_min: number | null;
  budget_max: number | null;
  currency: string;
  allow_over_budget: boolean;
  mandatory_specs: Record<string, SpecValue>;
  preferred_specs: Record<string, SpecValue>;
  excluded_features: string[];
  excluded_brands: string[];
  preferred_brands: string[];
  use_cases: string[];
  priorities: string[];
}

export interface Plan {
  requirements: Requirements;
  steps: string[];
  needs_clarification: boolean;
  clarification_questions: string[];
  assumptions: string[];
  parser: string;
}

export interface Importance { price: number; performance: number; reliability: number }

export interface Listing {
  id: number;
  provider: string;
  seller: string;
  price: number | null;
  currency: string;
  product_url: string | null;
  rating: number | null;
  review_count: number | null;
  availability: string;
  warranty_months: number | null;
  retrieved_at: string;
  data_mode: "demo" | "live";
}

export interface ScorePart { score: number; weight: number; available: boolean; contribution: number }
export interface Score { total: number; confidence: string; confidence_value: number; components: Record<string, ScorePart> }

export interface Theme { aspect: string; mentions: number; example: string }
export interface ReviewAnalysis {
  sufficient: boolean;
  message: string | null;
  score: number | null;
  source_data: { rating: number | null; review_count: number | null; reviews_analyzed: number; is_demo: boolean };
  interpretation: { method: string; positives: Theme[]; complaints: Theme[]; reliability_concerns: string[] };
}

export interface Trust {
  score: number;
  indicators: { name: string; status: string; detail: string }[];
  evidence: string[];
  missing: string[];
  warnings: string[];
  disclaimer: string;
}

export interface Check { name: string; required: string; actual: SpecValue; status: "pass" | "fail" | "unverified" }

export interface Candidate {
  product_id: number;
  title: string;
  brand: string | null;
  category: string;
  description: string | null;
  image_url: string | null;
  specs: Record<string, SpecValue>;
  listings: Listing[];
  best_listing: Listing | null;
  price: number | null;
  pros: string[];
  cons: string[];
  checks: Check[];
  missing_specs: string[];
  review: ReviewAnalysis;
  trust: Trust;
}

export interface Recommended extends Candidate {
  score: Score;
  rank: number;
  badges: string[];
  match_percent: number | null;
  explanation: string;
  preference_notes: string[];
}

export interface HeadToHead {
  winner: { product_id: number; title: string; score: number };
  other: { product_id: number; title: string; score: number };
  reasons: string[];
  trade_offs: string[];
  spec_differences: { spec: string; winner: SpecValue | null; other: SpecValue | null }[];
}

export interface SearchResults {
  plan: Plan;
  data_mode: "demo" | "live";
  llm_used: boolean;
  errors: string[];
  ranked?: Recommended[];
  rejected?: { product_id: number; title: string; price: number | null; reasons: string[] }[];
  verification?: { passed: boolean; checked: number; problems: string[] };
  head_to_head?: HeadToHead | null;
  stretch_options?: { product_id: number; title: string; price: number; note: string; over_budget: boolean }[];
  ai_summary?: string | null;
  importance?: Importance;
}

export interface Search {
  id: number;
  query: string;
  status: string;
  parsed_requirements: Requirements | null;
  results: SearchResults | null;
  error: string | null;
  created_at: string;
}

export interface SearchSummary { id: number; query: string; status: string; created_at: string; top_title: string | null; top_score: number | null }
export interface Page<T> { items: T[]; total: number; limit: number; offset: number }

export interface AgentEvent { id: number; agent: string; status: string; message: string; duration_ms: number | null; attempt: number; created_at: string }

export interface WatchItem {
  id: number;
  product_id: number;
  title: string;
  brand: string | null;
  category: string;
  target_price: number | null;
  percent_drop: number | null;
  baseline_price: number | null;
  current_price: number | null;
  change_pct: number | null;
  seller: string | null;
  observed_at: string | null;
  data_mode: string;
  alert_enabled: boolean;
  target_met: boolean;
}
export interface Watchlist { items: WatchItem[]; monitoring: { note: string; scheduler_enabled: boolean; interval_minutes: number } }

export interface Notification { id: number; type: string; message: string; is_read: boolean; created_at: string }

export interface PricePoint { listing_id: number; seller: string; price: number; currency: string; observed_at: string; source: string }
export interface PriceHistory {
  points: PricePoint[];
  stats: { current: number; lowest_recorded: number; highest_recorded: number; change_from_first_pct: number; observations: number } | null;
  last_updated: string | null;
  simulated: boolean;
}

export interface ProductDetail extends Candidate {
  data_mode: string;
  recommendation: { search_id: number; query: string; score: number; score_breakdown: Score; explanation: string; created_at: string } | null;
  watchlist_id: number | null;
  can_simulate: boolean;
}

export interface Comparison {
  products: { product_id: number; title: string; brand: string | null; score: number | null; pros: string[]; cons: string[]; price: number | null }[];
  comparable: boolean;
  reason?: string;
  rows: { label: string; values: (string | number | null)[]; best: number[] }[];
}

export interface Preferences {
  preferred_brands: string[];
  excluded_brands: string[];
  preferred_sellers: string[];
  preferred_features: string[];
  budget_min: number | null;
  budget_max: number | null;
  preferred_specs: Record<string, SpecValue>;
  importance: Importance;
  personalization_enabled: boolean;
  notifications_enabled: boolean;
  liked_products: number[];
  disliked_products: number[];
  product_titles: Record<string, string>;
}

export interface Health {
  status: string;
  demo_mode: boolean;
  database_engine: string;
  llm: { available: boolean; model: string };
  providers: { name: string; data_mode: string; configured: boolean; active: boolean }[];
}
