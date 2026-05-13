import React, { useEffect, useState } from 'react';
import { Layout } from '../components/Layout';
import { MetricCard } from '../components/MetricCard';
import { CityMap } from '../components/Map';
import { Activity, Thermometer, Train, Wind, Trophy } from 'lucide-react';
import { fetchVilles, fetchScoreQVT, fetchPredictionRetards, Ville, ScoreQVT, PredictionRetardsResponse } from '../services/api';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';

export const Dashboard: React.FC = () => {
  const [villes, setVilles] = useState<Ville[]>([]);
  const [scores, setScores] = useState<ScoreQVT[]>([]);
  const [predictions, setPredictions] = useState<PredictionRetardsResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      fetchVilles().catch(() => []),
      fetchScoreQVT().catch(() => []),
      fetchPredictionRetards().catch(() => null),
    ]).then(([v, s, p]) => {
      setVilles(v);
      setScores(s);
      setPredictions(p);
      setLoading(false);
    });
  }, []);

  const totalPop = villes.reduce((acc, v) => acc + v.population, 0);
  const avgTemp = scores.length > 0 ? scores.reduce((a, s) => a + s.avg_temperature, 0) / scores.length : 0;
  const avgRetard = scores.length > 0 ? scores.reduce((a, s) => a + s.avg_taux_retard, 0) / scores.length : 0;
  const avgNO2 = scores.length > 0 ? scores.reduce((a, s) => a + s.avg_no2, 0) / scores.length : 0;
  const bestCity = scores.length > 0 ? scores[0] : null;

  const qvtData = scores.map(s => ({
    ville: s.ville, Transport: +s.score_transport.toFixed(1),
    Air: +s.score_air.toFixed(1), Météo: +s.score_meteo.toFixed(1),
  }));

  const predData = predictions?.predictions.map(p => ({
    ville: p.ville, taux: p.taux_retard_predit,
  })) || [];

  return (
    <Layout>
      <div className="fade-in" style={{ display: 'flex', flexDirection: 'column', gap: '32px' }}>
        <header className="page-header">
          <h2>Tableau de Bord National</h2>
          <p>Vue d'ensemble — {villes.length} villes, {(totalPop / 1e6).toFixed(1)}M habitants</p>
        </header>

        <div className="grid-4">
          <MetricCard title="Villes Connectées" value={loading ? '...' : villes.length}
            subtitle={`${(totalPop / 1e6).toFixed(1)}M hab.`} icon={<Activity size={24} />} color="var(--accent-cyan)" />
          <MetricCard title="Température Moy." value={loading ? '...' : `${avgTemp.toFixed(1)}°C`}
            icon={<Thermometer size={24} />} color="var(--warning)" />
          <MetricCard title="Taux Retard SNCF" value={loading ? '...' : `${avgRetard.toFixed(1)}%`}
            icon={<Train size={24} />} color={avgRetard > 15 ? 'var(--danger)' : 'var(--success)'} />
          <MetricCard title="NO2 Moyen" value={loading ? '...' : `${avgNO2.toFixed(1)} µg/m³`}
            icon={<Wind size={24} />} color="var(--accent-purple)" />
        </div>

        {bestCity && (
          <div className="glass-panel" style={{ padding: '18px 24px', display: 'flex', alignItems: 'center', gap: '14px',
            background: 'linear-gradient(135deg, rgba(16,185,129,0.08), rgba(6,182,212,0.08))',
            borderColor: 'rgba(16,185,129,0.2)' }}>
            <Trophy size={26} color="var(--accent-emerald)" />
            <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>Meilleure QVT :</span>
            <span style={{ fontWeight: 700 }}>{bestCity.ville}</span>
            <span className="badge badge-success">{bestCity.score_total.toFixed(1)}/100</span>
          </div>
        )}

        {qvtData.length > 0 && (
          <div className="glass-panel-static chart-container">
            <h3>🏆 Score Qualité de Vie par Ville</h3>
            <ResponsiveContainer width="100%" height={320}>
              <BarChart data={qvtData} margin={{ top: 5, right: 30, left: 0, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" vertical={false} />
                <XAxis dataKey="ville" stroke="var(--text-muted)" tick={{ fill: 'var(--text-muted)', fontSize: 12 }} />
                <YAxis stroke="var(--text-muted)" tick={{ fill: 'var(--text-muted)' }} domain={[0, 100]} />
                <Tooltip contentStyle={{ backgroundColor: 'var(--bg-dark)', borderColor: 'var(--border-color)', borderRadius: '10px' }} />
                <Legend wrapperStyle={{ paddingTop: '12px' }} />
                <Bar dataKey="Transport" fill="var(--accent-blue)" stackId="a" radius={[4,4,0,0]} />
                <Bar dataKey="Air" fill="var(--accent-emerald)" stackId="a" />
                <Bar dataKey="Météo" fill="var(--accent-amber)" stackId="a" radius={[0,0,4,4]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}

        <div>
          <h3 style={{ fontSize: '1.2rem', marginBottom: '16px', fontWeight: 600 }}>🗺️ Carte Interactive</h3>
          <CityMap />
        </div>

        {predData.length > 0 && (
          <div className="glass-panel-static chart-container">
            <h3>🤖 Prédictions ML — Retards Mois Prochain</h3>
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={predData} margin={{ top: 5, right: 30, left: 0, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" vertical={false} />
                <XAxis dataKey="ville" stroke="var(--text-muted)" tick={{ fill: 'var(--text-muted)', fontSize: 12 }} />
                <YAxis stroke="var(--text-muted)" tick={{ fill: 'var(--text-muted)' }} />
                <Tooltip contentStyle={{ backgroundColor: 'var(--bg-dark)', borderColor: 'var(--border-color)', borderRadius: '10px' }} />
                <Bar dataKey="taux" name="Taux Prédit (%)" fill="var(--accent-purple)" radius={[6,6,0,0]} />
              </BarChart>
            </ResponsiveContainer>
            <div style={{ textAlign: 'center', marginTop: '8px' }}>
              <span className="badge badge-info">
                {predictions?.model_info.loaded ? '✅ XGBoost chargé' : '⚠️ Fallback'}
              </span>
            </div>
          </div>
        )}
      </div>
    </Layout>
  );
};
