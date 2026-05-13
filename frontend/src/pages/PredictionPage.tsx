import React, { useEffect, useState } from 'react';
import { Layout } from '../components/Layout';
import {
  fetchPredictionRetards, fetchPredictionPollution, fetchModelMetrics, fetchClustering,
  PredictionRetardsResponse, PredictionPollutionResponse, ModelMetrics, ClusteringResponse
} from '../services/api';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Legend
} from 'recharts';

const CLUSTER_COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4', '#ec4899'];

export const PredictionPage: React.FC = () => {
  const [tab, setTab] = useState<'retards' | 'pollution' | 'clustering'>('retards');
  const [retards, setRetards] = useState<PredictionRetardsResponse | null>(null);
  const [pollution, setPollution] = useState<PredictionPollutionResponse | null>(null);
  const [metrics, setMetrics] = useState<ModelMetrics | null>(null);
  const [clustering, setClustering] = useState<ClusteringResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      fetchPredictionRetards().catch(() => null),
      fetchPredictionPollution().catch(() => null),
      fetchModelMetrics().catch(() => null),
      fetchClustering().catch(() => null),
    ]).then(([r, p, m, c]) => {
      setRetards(r); setPollution(p); setMetrics(m); setClustering(c);
      setLoading(false);
    });
  }, []);

  const FeatureImportance: React.FC<{ data: Record<string, number>; color: string }> = ({ data, color }) => {
    const max = Math.max(...Object.values(data));
    return (
      <div>
        {Object.entries(data).map(([feat, imp]) => (
          <div key={feat} className="fi-bar-container">
            <div className="fi-bar-header">
              <span className="fi-bar-label">{feat}</span>
              <span className="fi-bar-value">{(imp * 100).toFixed(1)}%</span>
            </div>
            <div className="fi-bar-track">
              <div className="fi-bar-fill" style={{ width: `${(imp / max) * 100}%`, background: color }} />
            </div>
          </div>
        ))}
      </div>
    );
  };

  if (loading) return <Layout><div className="loading-spinner">Chargement des modèles ML...</div></Layout>;

  return (
    <Layout>
      <div className="fade-in" style={{ display: 'flex', flexDirection: 'column', gap: '32px' }}>
        <header className="page-header">
          <h2>Prédiction ML</h2>
          <p>Modèles XGBoost et clustering K-Means sur données réelles</p>
        </header>

        <div className="tabs">
          <button className={`tab ${tab === 'retards' ? 'active' : ''}`} onClick={() => setTab('retards')}>🚄 Retards</button>
          <button className={`tab ${tab === 'pollution' ? 'active' : ''}`} onClick={() => setTab('pollution')}>🌫️ Pollution</button>
          <button className={`tab ${tab === 'clustering' ? 'active' : ''}`} onClick={() => setTab('clustering')}>🗺️ Clustering</button>
        </div>

        {/* Retards Tab */}
        {tab === 'retards' && retards && (
          <>
            <div className="glass-panel-static chart-container">
              <h3>Taux de Retard Prédit — Mois Prochain</h3>
              <div style={{ marginBottom: '12px' }}>
                <span className="badge badge-info">{retards.model_info.type}</span>
                <span className="badge badge-success" style={{ marginLeft: '8px' }}>
                  {retards.model_info.loaded ? '✅ Chargé' : '❌ Fallback'}
                </span>
              </div>
              <ResponsiveContainer width="100%" height={320}>
                <BarChart data={retards.predictions} margin={{ top: 5, right: 30, left: 0, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" vertical={false} />
                  <XAxis dataKey="ville" stroke="var(--text-muted)" tick={{ fill: 'var(--text-muted)', fontSize: 12 }} />
                  <YAxis stroke="var(--text-muted)" tick={{ fill: 'var(--text-muted)' }} unit="%" />
                  <Tooltip contentStyle={{ backgroundColor: 'var(--bg-dark)', borderColor: 'var(--border-color)', borderRadius: '10px' }}
                    formatter={(v: number) => [`${v.toFixed(2)}%`, 'Taux prédit']} />
                  <Bar dataKey="taux_retard_predit" name="Taux prédit (%)" fill="var(--accent-blue)" radius={[6,6,0,0]}
                    label={{ position: 'top', fill: 'var(--text-muted)', fontSize: 11, formatter: (v: number) => `${v}%` }} />
                </BarChart>
              </ResponsiveContainer>
            </div>

            {metrics?.retards && (
              <div className="grid-2">
                <div className="glass-panel-static" style={{ padding: '24px' }}>
                  <h3 style={{ fontSize: '1rem', marginBottom: '16px' }}>📊 Métriques du Modèle</h3>
                  <div className="stat-row"><span className="stat-label">RMSE</span><span className="stat-value">{metrics.retards.rmse}</span></div>
                  <div className="stat-row"><span className="stat-label">MAE</span><span className="stat-value">{metrics.retards.mae}</span></div>
                  <div className="stat-row"><span className="stat-label">R²</span><span className="stat-value">{metrics.retards.r2}</span></div>
                  <div className="stat-row"><span className="stat-label">Features</span><span className="stat-value">{metrics.retards.features?.length || 0}</span></div>
                </div>
                <div className="glass-panel-static" style={{ padding: '24px' }}>
                  <h3 style={{ fontSize: '1rem', marginBottom: '16px' }}>🎯 Feature Importance</h3>
                  {metrics.retards.feature_importance && (
                    <FeatureImportance data={metrics.retards.feature_importance} color="var(--accent-blue)" />
                  )}
                </div>
              </div>
            )}
          </>
        )}

        {/* Pollution Tab */}
        {tab === 'pollution' && pollution && (
          <>
            <div className="glass-panel-static chart-container">
              <h3>Concentration NO2 Prédite — Demain</h3>
              <div style={{ marginBottom: '12px' }}>
                <span className="badge badge-purple">{pollution.model_info.type}</span>
                <span className="badge badge-success" style={{ marginLeft: '8px' }}>
                  {pollution.model_info.loaded ? '✅ Chargé' : '❌ Fallback'}
                </span>
              </div>
              <ResponsiveContainer width="100%" height={320}>
                <BarChart data={pollution.predictions} margin={{ top: 5, right: 30, left: 0, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" vertical={false} />
                  <XAxis dataKey="ville" stroke="var(--text-muted)" tick={{ fill: 'var(--text-muted)', fontSize: 12 }} />
                  <YAxis stroke="var(--text-muted)" tick={{ fill: 'var(--text-muted)' }} unit=" µg/m³" />
                  <Tooltip contentStyle={{ backgroundColor: 'var(--bg-dark)', borderColor: 'var(--border-color)', borderRadius: '10px' }}
                    formatter={(v: number) => [`${v.toFixed(2)} µg/m³`, 'NO2 prédit']} />
                  <Bar dataKey="no2_predit" name="NO2 (µg/m³)" fill="var(--accent-purple)" radius={[6,6,0,0]}
                    label={{ position: 'top', fill: 'var(--text-muted)', fontSize: 11, formatter: (v: number) => v.toFixed(1) }} />
                </BarChart>
              </ResponsiveContainer>
            </div>

            {metrics?.pollution && (
              <div className="grid-2">
                <div className="glass-panel-static" style={{ padding: '24px' }}>
                  <h3 style={{ fontSize: '1rem', marginBottom: '16px' }}>📊 Métriques du Modèle</h3>
                  <div className="stat-row"><span className="stat-label">RMSE</span><span className="stat-value">{metrics.pollution.rmse}</span></div>
                  <div className="stat-row"><span className="stat-label">MAE</span><span className="stat-value">{metrics.pollution.mae}</span></div>
                  <div className="stat-row"><span className="stat-label">R²</span><span className="stat-value">{metrics.pollution.r2}</span></div>
                </div>
                <div className="glass-panel-static" style={{ padding: '24px' }}>
                  <h3 style={{ fontSize: '1rem', marginBottom: '16px' }}>🎯 Feature Importance</h3>
                  {metrics.pollution.feature_importance && (
                    <FeatureImportance data={metrics.pollution.feature_importance} color="var(--accent-purple)" />
                  )}
                </div>
              </div>
            )}
          </>
        )}

        {/* Clustering Tab */}
        {tab === 'clustering' && clustering && clustering.villes.length > 0 && (
          <>
            <div className="glass-panel-static" style={{ padding: '24px' }}>
              <div style={{ display: 'flex', gap: '24px', flexWrap: 'wrap', alignItems: 'center' }}>
                <div>
                  <span style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>Clusters</span>
                  <div className="metric-value">{clustering.n_clusters}</div>
                </div>
                <div>
                  <span style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>Silhouette Score</span>
                  <div className="metric-value">{clustering.silhouette_score.toFixed(4)}</div>
                </div>
                <div style={{ flex: 1 }}>
                  <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                    {Object.entries(clustering.cluster_profiles).map(([id, p]) => (
                      <div key={id} className="badge" style={{
                        background: `${CLUSTER_COLORS[+id % CLUSTER_COLORS.length]}20`,
                        color: CLUSTER_COLORS[+id % CLUSTER_COLORS.length],
                        border: `1px solid ${CLUSTER_COLORS[+id % CLUSTER_COLORS.length]}40`,
                      }}>
                        {p.name} ({p.n_villes})
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>

            <div className="grid-2">
              {Object.entries(clustering.cluster_profiles).map(([id, profile]) => (
                <div key={id} className="glass-panel-static" style={{ padding: '24px' }}>
                  <h3 style={{ fontSize: '1rem', marginBottom: '8px', color: CLUSTER_COLORS[+id % CLUSTER_COLORS.length] }}>
                    {profile.name}
                  </h3>
                  <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: '12px' }}>
                    {profile.villes.join(', ')}
                  </p>
                  <div className="stat-row">
                    <span className="stat-label">Retard moy.</span>
                    <span className="stat-value">{profile.avg_values.avg_taux_retard?.toFixed(1)}%</span>
                  </div>
                  <div className="stat-row">
                    <span className="stat-label">NO2 moy.</span>
                    <span className="stat-value">{profile.avg_values.avg_no2?.toFixed(1)} µg/m³</span>
                  </div>
                  <div className="stat-row">
                    <span className="stat-label">Température</span>
                    <span className="stat-value">{profile.avg_values.avg_temperature?.toFixed(1)}°C</span>
                  </div>
                </div>
              ))}
            </div>

            <div className="glass-panel-static chart-container">
              <h3>Radar — Profils des Clusters</h3>
              <ResponsiveContainer width="100%" height={400}>
                <RadarChart data={[
                  { metric: 'Retards', ...Object.fromEntries(Object.entries(clustering.cluster_profiles).map(([id, p]) => [p.name, p.avg_values.avg_taux_retard || 0])) },
                  { metric: 'NO2', ...Object.fromEntries(Object.entries(clustering.cluster_profiles).map(([id, p]) => [p.name, p.avg_values.avg_no2 || 0])) },
                  { metric: 'PM10', ...Object.fromEntries(Object.entries(clustering.cluster_profiles).map(([id, p]) => [p.name, p.avg_values.avg_pm10 || 0])) },
                  { metric: 'Temp.', ...Object.fromEntries(Object.entries(clustering.cluster_profiles).map(([id, p]) => [p.name, p.avg_values.avg_temperature || 0])) },
                  { metric: 'Précip.', ...Object.fromEntries(Object.entries(clustering.cluster_profiles).map(([id, p]) => [p.name, p.avg_values.avg_precipitations || 0])) },
                ]}>
                  <PolarGrid stroke="var(--border-color)" />
                  <PolarAngleAxis dataKey="metric" tick={{ fill: 'var(--text-muted)', fontSize: 12 }} />
                  <PolarRadiusAxis tick={{ fill: 'var(--text-dim)', fontSize: 10 }} />
                  {Object.entries(clustering.cluster_profiles).map(([id, p], i) => (
                    <Radar key={id} name={p.name} dataKey={p.name}
                      stroke={CLUSTER_COLORS[i % CLUSTER_COLORS.length]}
                      fill={CLUSTER_COLORS[i % CLUSTER_COLORS.length]} fillOpacity={0.15} strokeWidth={2} />
                  ))}
                  <Legend wrapperStyle={{ paddingTop: '16px' }} />
                  <Tooltip contentStyle={{ backgroundColor: 'var(--bg-dark)', borderColor: 'var(--border-color)', borderRadius: '10px' }} />
                </RadarChart>
              </ResponsiveContainer>
            </div>
          </>
        )}
      </div>
    </Layout>
  );
};
