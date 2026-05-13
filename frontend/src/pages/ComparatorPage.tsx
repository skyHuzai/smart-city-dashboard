import React, { useEffect, useState } from 'react';
import { Layout } from '../components/Layout';
import {
  fetchVilles, fetchScoreQVT, fetchPredictionRetards, fetchPredictionPollution,
  fetchVilleCluster, Ville, ScoreQVT, PredictionRetard, PredictionPollution
} from '../services/api';
import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend
} from 'recharts';

export const ComparatorPage: React.FC = () => {
  const [villes, setVilles] = useState<Ville[]>([]);
  const [ville1, setVille1] = useState('Paris');
  const [ville2, setVille2] = useState('Lyon');
  const [scores, setScores] = useState<ScoreQVT[]>([]);
  const [retards, setRetards] = useState<PredictionRetard[]>([]);
  const [pollutions, setPollutions] = useState<PredictionPollution[]>([]);
  const [cluster1, setCluster1] = useState<any>(null);
  const [cluster2, setCluster2] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchVilles().then(v => setVilles(v)).catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    Promise.all([
      fetchScoreQVT().catch(() => []),
      fetchPredictionRetards().catch(() => ({ predictions: [] })),
      fetchPredictionPollution().catch(() => ({ predictions: [] })),
      fetchVilleCluster(ville1).catch(() => null),
      fetchVilleCluster(ville2).catch(() => null),
    ]).then(([s, r, p, c1, c2]) => {
      setScores(s);
      setRetards(r?.predictions || []);
      setPollutions(p?.predictions || []);
      setCluster1(c1);
      setCluster2(c2);
      setLoading(false);
    });
  }, [ville1, ville2]);

  const s1 = scores.find(s => s.ville === ville1);
  const s2 = scores.find(s => s.ville === ville2);
  const r1 = retards.find(r => r.ville === ville1);
  const r2 = retards.find(r => r.ville === ville2);
  const p1 = pollutions.find(p => p.ville === ville1);
  const p2 = pollutions.find(p => p.ville === ville2);

  // Radar data
  const radarData = s1 && s2 ? [
    { metric: 'Transport', [ville1]: s1.score_transport, [ville2]: s2.score_transport },
    { metric: 'Air', [ville1]: s1.score_air, [ville2]: s2.score_air },
    { metric: 'Météo', [ville1]: s1.score_meteo, [ville2]: s2.score_meteo },
  ] : [];

  // Comparison bar data
  const barData = [];
  if (s1 && s2) {
    barData.push(
      { metric: 'Score QVT', [ville1]: s1.score_total, [ville2]: s2.score_total },
      { metric: 'Taux Retard (%)', [ville1]: s1.avg_taux_retard, [ville2]: s2.avg_taux_retard },
      { metric: 'NO2 (µg/m³)', [ville1]: s1.avg_no2, [ville2]: s2.avg_no2 },
      { metric: 'Temp. (°C)', [ville1]: s1.avg_temperature, [ville2]: s2.avg_temperature },
    );
  }

  const CompareRow: React.FC<{label: string; val1: string; val2: string; better?: 1|2|null}> = ({label, val1, val2, better}) => (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 120px 1fr', gap: '12px', padding: '12px 0', borderBottom: '1px solid var(--border-color)', alignItems: 'center' }}>
      <div style={{ textAlign: 'right', fontWeight: better === 1 ? 700 : 400, color: better === 1 ? 'var(--accent-emerald)' : 'var(--text-main)' }}>{val1}</div>
      <div style={{ textAlign: 'center', color: 'var(--text-muted)', fontSize: '0.8rem' }}>{label}</div>
      <div style={{ textAlign: 'left', fontWeight: better === 2 ? 700 : 400, color: better === 2 ? 'var(--accent-emerald)' : 'var(--text-main)' }}>{val2}</div>
    </div>
  );

  if (loading) return <Layout><div className="loading-spinner">Chargement du comparateur...</div></Layout>;

  return (
    <Layout>
      <div className="fade-in" style={{ display: 'flex', flexDirection: 'column', gap: '32px' }}>
        <header className="page-header">
          <h2>Comparateur de Villes</h2>
          <p>Comparez deux villes sur tous les indicateurs</p>
        </header>

        {/* City selectors */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px', flexWrap: 'wrap' }}>
          <select className="select-control" value={ville1} onChange={e => setVille1(e.target.value)}>
            {villes.map(v => <option key={v.id} value={v.nom}>{v.nom}</option>)}
          </select>
          <div className="comparator-vs">VS</div>
          <select className="select-control" value={ville2} onChange={e => setVille2(e.target.value)}>
            {villes.map(v => <option key={v.id} value={v.nom}>{v.nom}</option>)}
          </select>
        </div>

        {/* Head-to-head stats */}
        {s1 && s2 && (
          <div className="glass-panel-static" style={{ padding: '24px' }}>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 120px 1fr', gap: '12px', marginBottom: '8px' }}>
              <div style={{ textAlign: 'right', fontWeight: 700, color: 'var(--accent-blue)', fontSize: '1.1rem' }}>{ville1}</div>
              <div></div>
              <div style={{ textAlign: 'left', fontWeight: 700, color: 'var(--accent-purple)', fontSize: '1.1rem' }}>{ville2}</div>
            </div>
            <CompareRow label="Score QVT" val1={s1.score_total.toFixed(1)} val2={s2.score_total.toFixed(1)} better={s1.score_total > s2.score_total ? 1 : 2} />
            <CompareRow label="Taux Retard" val1={`${s1.avg_taux_retard.toFixed(1)}%`} val2={`${s2.avg_taux_retard.toFixed(1)}%`} better={s1.avg_taux_retard < s2.avg_taux_retard ? 1 : 2} />
            <CompareRow label="NO2 moy." val1={`${s1.avg_no2.toFixed(1)} µg/m³`} val2={`${s2.avg_no2.toFixed(1)} µg/m³`} better={s1.avg_no2 < s2.avg_no2 ? 1 : 2} />
            <CompareRow label="Température" val1={`${s1.avg_temperature.toFixed(1)}°C`} val2={`${s2.avg_temperature.toFixed(1)}°C`} better={null} />
            {r1 && r2 && <CompareRow label="Retard prédit" val1={`${r1.taux_retard_predit}%`} val2={`${r2.taux_retard_predit}%`} better={r1.taux_retard_predit < r2.taux_retard_predit ? 1 : 2} />}
            {p1 && p2 && <CompareRow label="NO2 prédit" val1={`${p1.no2_predit} µg/m³`} val2={`${p2.no2_predit} µg/m³`} better={p1.no2_predit < p2.no2_predit ? 1 : 2} />}
            {cluster1?.cluster_profile && cluster2?.cluster_profile && (
              <CompareRow label="Cluster" val1={cluster1.cluster_profile.name} val2={cluster2.cluster_profile.name} better={null} />
            )}
          </div>
        )}

        <div className="grid-2">
          {/* Radar Chart */}
          {radarData.length > 0 && (
            <div className="glass-panel-static chart-container">
              <h3>Radar QVT</h3>
              <ResponsiveContainer width="100%" height={320}>
                <RadarChart data={radarData}>
                  <PolarGrid stroke="var(--border-color)" />
                  <PolarAngleAxis dataKey="metric" tick={{ fill: 'var(--text-muted)', fontSize: 12 }} />
                  <PolarRadiusAxis tick={{ fill: 'var(--text-dim)', fontSize: 10 }} domain={[0, 100]} />
                  <Radar name={ville1} dataKey={ville1} stroke="var(--accent-blue)" fill="var(--accent-blue)" fillOpacity={0.2} strokeWidth={2} />
                  <Radar name={ville2} dataKey={ville2} stroke="var(--accent-purple)" fill="var(--accent-purple)" fillOpacity={0.2} strokeWidth={2} />
                  <Legend wrapperStyle={{ paddingTop: '12px' }} />
                  <Tooltip contentStyle={{ backgroundColor: 'var(--bg-dark)', borderColor: 'var(--border-color)', borderRadius: '10px' }} />
                </RadarChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* Bar comparison */}
          {barData.length > 0 && (
            <div className="glass-panel-static chart-container">
              <h3>Comparaison Directe</h3>
              <ResponsiveContainer width="100%" height={320}>
                <BarChart data={barData} margin={{ top: 5, right: 30, left: 0, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" vertical={false} />
                  <XAxis dataKey="metric" stroke="var(--text-muted)" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
                  <YAxis stroke="var(--text-muted)" tick={{ fill: 'var(--text-muted)' }} />
                  <Tooltip contentStyle={{ backgroundColor: 'var(--bg-dark)', borderColor: 'var(--border-color)', borderRadius: '10px' }} />
                  <Legend wrapperStyle={{ paddingTop: '12px' }} />
                  <Bar dataKey={ville1} fill="var(--accent-blue)" radius={[4,4,0,0]} />
                  <Bar dataKey={ville2} fill="var(--accent-purple)" radius={[4,4,0,0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>
    </Layout>
  );
};
