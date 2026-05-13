import React, { useEffect, useState } from 'react';
import { Layout } from '../components/Layout';
import {
  fetchVilles, fetchCorrelation, fetchSaisonnalite, fetchResilience, fetchHeatmap,
  Ville, CorrelationResponse, SaisonnaliteData, ResilienceData, HeatmapData
} from '../services/api';
import {
  ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  LineChart, Line, BarChart, Bar, Legend
} from 'recharts';

const MOIS_NOMS = ['Jan','Fév','Mar','Avr','Mai','Jun','Jul','Aoû','Sep','Oct','Nov','Déc'];
const JOURS = ['Lun','Mar','Mer','Jeu','Ven','Sam','Dim'];

export const IndicateursPage: React.FC = () => {
  const [villes, setVilles] = useState<Ville[]>([]);
  const [ville, setVille] = useState('Paris');
  const [corr, setCorr] = useState<CorrelationResponse | null>(null);
  const [saison, setSaison] = useState<SaisonnaliteData[]>([]);
  const [resil, setResil] = useState<ResilienceData[]>([]);
  const [heatmap, setHeatmap] = useState<HeatmapData[]>([]);
  const [pollTab, setPollTab] = useState<'no2'|'pm10'>('no2');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchVilles().then(v => { setVilles(v); }).catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    Promise.all([
      fetchCorrelation(ville).catch(() => null),
      fetchSaisonnalite().catch(() => []),
      fetchResilience().catch(() => []),
      fetchHeatmap(ville).catch(() => []),
    ]).then(([c, s, r, h]) => {
      setCorr(c); setSaison(s); setResil(r); setHeatmap(h);
      setLoading(false);
    });
  }, [ville]);

  // Build heatmap grid
  const heatGrid: Record<string, Record<number, number>> = {};
  heatmap.forEach(d => { if (!heatGrid[d.jour_nom]) heatGrid[d.jour_nom] = {}; heatGrid[d.jour_nom][d.mois] = d.avg_taux_retard; });
  const heatMax = Math.max(...heatmap.map(d => d.avg_taux_retard), 1);
  const heatColor = (v: number) => {
    const t = Math.min(v / heatMax, 1);
    const r = Math.round(255 * t); const g = Math.round(200 * (1 - t)); const b = Math.round(60 * (1 - t));
    return `rgb(${r},${g},${b})`;
  };

  // Group saisonnalite by ville for line chart
  const villeColors: Record<string, string> = {};
  const palette = ['#3b82f6','#10b981','#f59e0b','#ef4444','#8b5cf6','#06b6d4','#ec4899','#84cc16','#f97316','#6366f1'];
  const uniqueVilles = [...new Set(saison.map(s => s.ville))];
  uniqueVilles.forEach((v, i) => { villeColors[v] = palette[i % palette.length]; });

  const saisonByMois: Record<number, Record<string, number>> = {};
  saison.forEach(s => {
    if (!saisonByMois[s.mois]) saisonByMois[s.mois] = { mois: s.mois } as any;
    saisonByMois[s.mois][`${s.ville}_no2`] = s.avg_no2;
    saisonByMois[s.mois][`${s.ville}_pm10`] = s.avg_pm10;
  });
  const saisonData = Object.values(saisonByMois).sort((a: any, b: any) => a.mois - b.mois);

  if (loading) return <Layout><div className="loading-spinner">Chargement des indicateurs...</div></Layout>;

  return (
    <Layout>
      <div className="fade-in" style={{ display: 'flex', flexDirection: 'column', gap: '32px' }}>
        <header className="page-header">
          <h2>Indicateurs d'Analyse</h2>
          <p>5 indicateurs clés basés sur les données réelles de transport, météo et pollution</p>
        </header>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <label style={{ color: 'var(--text-muted)', fontSize: '0.875rem' }}>Ville :</label>
          <select className="select-control" value={ville} onChange={e => setVille(e.target.value)}>
            {villes.map(v => <option key={v.id} value={v.nom}>{v.nom}</option>)}
          </select>
        </div>

        {/* 1. Corrélation Pluie / Retards */}
        <div className="glass-panel-static chart-container">
          <h3>1. 🌧️ Corrélation Précipitations ↔ Retards</h3>
          <div className="grid-2">
            <div>
              {corr?.data && corr.data.length > 0 ? (
                <ResponsiveContainer width="100%" height={300}>
                  <ScatterChart margin={{ top: 10, right: 20, bottom: 10, left: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" />
                    <XAxis dataKey="precipitations" name="Précipitations (mm)" stroke="var(--text-muted)"
                      tick={{ fill: 'var(--text-muted)' }} label={{ value: 'Précipitations (mm)', position: 'bottom', fill: 'var(--text-dim)', fontSize: 12 }} />
                    <YAxis dataKey="taux_retard" name="Taux de Retard (%)" stroke="var(--text-muted)"
                      tick={{ fill: 'var(--text-muted)' }} label={{ value: 'Retard (%)', angle: -90, position: 'insideLeft', fill: 'var(--text-dim)', fontSize: 12 }} />
                    <Tooltip contentStyle={{ backgroundColor: 'var(--bg-dark)', borderColor: 'var(--border-color)', borderRadius: '10px' }}
                      formatter={(val: number) => val.toFixed(2)} />
                    <Scatter data={corr.data} fill="var(--accent-cyan)" fillOpacity={0.7} />
                  </ScatterChart>
                </ResponsiveContainer>
              ) : <div className="chart-empty">Données insuffisantes</div>}
            </div>
            <div style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <div className="stat-row">
                <span className="stat-label">Coefficient de Pearson</span>
                <span className="stat-value" style={{ color: 'var(--accent-cyan)' }}>
                  {corr?.pearson_r != null ? corr.pearson_r.toFixed(4) : 'N/A'}
                </span>
              </div>
              <div className="stat-row">
                <span className="stat-label">Interprétation</span>
                <span className="stat-value" style={{ fontSize: '0.85rem' }}>
                  {corr?.pearson_p_interpretation || 'N/A'}
                </span>
              </div>
              <div className="stat-row">
                <span className="stat-label">Points de données</span>
                <span className="stat-value">{corr?.data?.length || 0}</span>
              </div>
            </div>
          </div>
        </div>

        {/* 2. Saisonnalité Pollution */}
        <div className="glass-panel-static chart-container">
          <h3>2. 🌫️ Saisonnalité de la Pollution</h3>
          <div className="tabs">
            <button className={`tab ${pollTab === 'no2' ? 'active' : ''}`} onClick={() => setPollTab('no2')}>NO2</button>
            <button className={`tab ${pollTab === 'pm10' ? 'active' : ''}`} onClick={() => setPollTab('pm10')}>PM10</button>
          </div>
          {saisonData.length > 0 ? (
            <ResponsiveContainer width="100%" height={320}>
              <LineChart data={saisonData} margin={{ top: 5, right: 30, left: 0, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" vertical={false} />
                <XAxis dataKey="mois" stroke="var(--text-muted)" tick={{ fill: 'var(--text-muted)' }}
                  tickFormatter={(m: number) => MOIS_NOMS[m - 1] || ''} />
                <YAxis stroke="var(--text-muted)" tick={{ fill: 'var(--text-muted)' }}
                  label={{ value: pollTab === 'no2' ? 'NO2 (µg/m³)' : 'PM10 (µg/m³)', angle: -90, position: 'insideLeft', fill: 'var(--text-dim)', fontSize: 12 }} />
                <Tooltip contentStyle={{ backgroundColor: 'var(--bg-dark)', borderColor: 'var(--border-color)', borderRadius: '10px' }}
                  labelFormatter={(m: number) => MOIS_NOMS[m - 1]} />
                <Legend wrapperStyle={{ paddingTop: '12px' }} />
                {uniqueVilles.map(v => (
                  <Line key={v} type="monotone" dataKey={`${v}_${pollTab}`} name={v}
                    stroke={villeColors[v]} strokeWidth={2} dot={{ r: 3 }} />
                ))}
              </LineChart>
            </ResponsiveContainer>
          ) : <div className="chart-empty">Aucune donnée</div>}
        </div>

        {/* 3. Villes Résilientes */}
        <div className="glass-panel-static chart-container">
          <h3>3. 🏋️ Classement des Villes Résilientes</h3>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', marginTop: '-12px', marginBottom: '16px' }}>
            Capacité à maintenir le service ferroviaire malgré les intempéries
          </p>
          {resil.length > 0 ? (
            <ResponsiveContainer width="100%" height={320}>
              <BarChart data={resil} margin={{ top: 5, right: 30, left: 0, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" vertical={false} />
                <XAxis dataKey="ville" stroke="var(--text-muted)" tick={{ fill: 'var(--text-muted)', fontSize: 12 }} />
                <YAxis stroke="var(--text-muted)" tick={{ fill: 'var(--text-muted)' }} domain={[0, 100]} />
                <Tooltip contentStyle={{ backgroundColor: 'var(--bg-dark)', borderColor: 'var(--border-color)', borderRadius: '10px' }} />
                <Bar dataKey="score_resilience" name="Score Résilience" radius={[6,6,0,0]}
                  fill="var(--accent-emerald)" label={{ position: 'top', fill: 'var(--text-muted)', fontSize: 11, formatter: (v: number) => v.toFixed(1) }} />
              </BarChart>
            </ResponsiveContainer>
          ) : <div className="chart-empty">Données insuffisantes</div>}
        </div>

        {/* 4. Heatmap Retards */}
        <div className="glass-panel-static chart-container">
          <h3>4. 🗓️ Heatmap des Retards — {ville}</h3>
          {heatmap.length > 0 ? (
            <div style={{ overflowX: 'auto' }}>
              <div className="heatmap-grid" style={{ gridTemplateColumns: `80px repeat(12, 1fr)`, width: '100%', minWidth: '600px' }}>
                <div className="heatmap-label"></div>
                {MOIS_NOMS.map(m => <div key={m} className="heatmap-label">{m}</div>)}
                {JOURS.map(j => (
                  <React.Fragment key={j}>
                    <div className="heatmap-label">{j}</div>
                    {Array.from({ length: 12 }, (_, mi) => {
                      const val = heatGrid[j]?.[mi + 1];
                      return (
                        <div key={mi} className="heatmap-cell"
                          style={{ backgroundColor: val != null ? heatColor(val) : 'rgba(255,255,255,0.03)' }}
                          title={val != null ? `${j}, ${MOIS_NOMS[mi]}: ${val.toFixed(1)}%` : 'N/A'}>
                          {val != null ? val.toFixed(0) : ''}
                        </div>
                      );
                    })}
                  </React.Fragment>
                ))}
              </div>
              <div style={{ display: 'flex', justifyContent: 'center', gap: '16px', marginTop: '16px', fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                <span>🟢 Faible</span><span>🟡 Moyen</span><span>🔴 Élevé</span>
              </div>
            </div>
          ) : <div className="chart-empty">Pas de données heatmap</div>}
        </div>
      </div>
    </Layout>
  );
};
