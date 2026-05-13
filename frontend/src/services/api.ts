const API_BASE_URL = 'http://localhost:8000';

// ─── Types de base ─────────────────────────────────────────────────────────

export interface Ville {
  id: number;
  nom: string;
  lat: number;
  lon: number;
  region: string;
  population: number;
}

export interface PollutionData {
  ville: string;
  date: string;
  no2: number | null;
  pm10: number | null;
  pm2_5: number | null;
  temperature_moy: number | null;
  precipitations: number | null;
}

export interface RetardData {
  ville: string;
  date: string;
  total_trains: number | null;
  trains_retardes: number | null;
  trains_annules: number | null;
  taux_retard: number | null;
}

// ─── Types Indicateurs ─────────────────────────────────────────────────────

export interface CorrelationPoint {
  ville: string;
  precipitations: number;
  taux_retard: number;
  mois: number;
}

export interface CorrelationResponse {
  data: CorrelationPoint[];
  pearson_r: number | null;
  pearson_p: number | null;
  pearson_p_interpretation: string;
}

export interface SaisonnaliteData {
  ville: string;
  mois: number;
  avg_no2: number;
  avg_pm10: number;
  avg_pm2_5: number;
}

export interface ResilienceData {
  ville: string;
  score_resilience: number;
  avg_taux_retard_intemperies: number;
  avg_taux_retard_normal: number;
  nb_mois_intemperies: number;
}

export interface HeatmapData {
  jour_semaine: number;
  jour_nom: string;
  mois: number;
  avg_taux_retard: number;
}

export interface ScoreQVT {
  ville: string;
  score_total: number;
  score_transport: number;
  score_air: number;
  score_meteo: number;
  avg_taux_retard: number;
  avg_no2: number;
  avg_temperature: number;
}

// ─── Types Prédiction ──────────────────────────────────────────────────────

export interface PredictionRetard {
  ville: string;
  taux_retard_predit: number;
  confiance: string;
  features_utilisees: Record<string, number>;
  message: string;
}

export interface PredictionRetardsResponse {
  predictions: PredictionRetard[];
  model_info: {
    type: string;
    loaded: boolean;
    features: string[];
  };
}

export interface PredictionPollution {
  ville: string;
  no2_predit: number;
  confiance: string;
  features_utilisees: Record<string, number>;
  message: string;
}

export interface PredictionPollutionResponse {
  predictions: PredictionPollution[];
  model_info: {
    type: string;
    loaded: boolean;
    target: string;
    features: string[];
  };
}

export interface ModelMetrics {
  retards: {
    rmse: number;
    mae: number;
    r2: number;
    features: string[];
    feature_importance: Record<string, number>;
  } | null;
  pollution: {
    rmse: number;
    mae: number;
    r2: number;
    features: string[];
    feature_importance: Record<string, number>;
  } | null;
  clustering: {
    n_clusters: number;
    silhouette_score: number;
  } | null;
}

// ─── Types Clustering ──────────────────────────────────────────────────────

export interface VilleCluster {
  ville_id: number;
  ville_nom: string;
  region: string;
  population: number;
  lat: number;
  lon: number;
  cluster: number;
  cluster_name: string;
  features: Record<string, number>;
}

export interface ClusterProfile {
  name: string;
  n_villes: number;
  villes: string[];
  center: Record<string, number>;
  avg_values: Record<string, number>;
}

export interface ClusteringResponse {
  n_clusters: number;
  silhouette_score: number;
  features: string[];
  villes: VilleCluster[];
  cluster_profiles: Record<string, ClusterProfile>;
}

// ─── API Calls ─────────────────────────────────────────────────────────────

async function apiFetch<T>(endpoint: string, params?: Record<string, string>): Promise<T> {
  const url = new URL(`${API_BASE_URL}${endpoint}`);
  if (params) {
    Object.entries(params).forEach(([k, v]) => url.searchParams.set(k, v));
  }
  const response = await fetch(url.toString());
  if (!response.ok) throw new Error(`API Error: ${response.status} ${response.statusText}`);
  return response.json();
}

// Base
export const fetchVilles = () => apiFetch<Ville[]>('/villes');

export const fetchPollution = (ville: string, dateDebut: string, dateFin: string) =>
  apiFetch<PollutionData[]>('/pollution/', { ville, date_debut: dateDebut, date_fin: dateFin });

export const fetchRetards = (ville: string, mois?: string) =>
  apiFetch<RetardData[]>('/retards/', mois ? { ville, mois } : { ville });

// Air Quality
export const fetchAirQuality = (ville: string, dateDebut: string, dateFin: string) =>
  apiFetch<PollutionData[]>('/air-quality/', { ville, date_debut: dateDebut, date_fin: dateFin });

// Indicateurs
export const fetchCorrelation = (ville?: string) =>
  apiFetch<CorrelationResponse>('/indicateurs/correlation-pluie-retards', ville ? { ville } : undefined);

export const fetchSaisonnalite = () =>
  apiFetch<SaisonnaliteData[]>('/indicateurs/saisonnalite-pollution');

export const fetchResilience = () =>
  apiFetch<ResilienceData[]>('/indicateurs/resilience');

export const fetchHeatmap = (ville?: string) =>
  apiFetch<HeatmapData[]>('/indicateurs/heatmap-retards', ville ? { ville } : undefined);

export const fetchScoreQVT = () =>
  apiFetch<ScoreQVT[]>('/indicateurs/score-qualite-vie');

// Prédictions ML
export const fetchPredictionRetards = (ville?: string) =>
  apiFetch<PredictionRetardsResponse>('/predict/retards', ville ? { ville } : undefined);

export const fetchPredictionPollution = (ville?: string) =>
  apiFetch<PredictionPollutionResponse>('/predict/pollution', ville ? { ville } : undefined);

export const fetchModelMetrics = () =>
  apiFetch<ModelMetrics>('/predict/metrics');

// Clustering
export const fetchClustering = () =>
  apiFetch<ClusteringResponse>('/clustering/');

export const fetchVilleCluster = (villeNom: string) =>
  apiFetch<{ ville: VilleCluster; cluster_profile: ClusterProfile; similar_cities: string[] }>(`/clustering/ville/${villeNom}`);
