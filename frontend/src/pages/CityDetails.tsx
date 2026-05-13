import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Layout } from '../components/Layout';
import { WeatherChart, DelayChart } from '../components/Charts';
import {
  fetchPollution, fetchRetards, fetchAirQuality, fetchPredictionRetards,
  fetchPredictionPollution, fetchVilleCluster,
  PollutionData, RetardData, PredictionRetard, PredictionPollution
} from '../services/api';
import { ArrowLeft, Train, Wind, Thermometer, MapPin } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area } from 'recharts';

export const CityDetails: React.FC = () => {
  const { nom } = useParams<{ nom: string }>();
  const navigate = useNavigate();
  const [weatherData, setWeatherData] = useState<PollutionData[]>([]);
  const [delayData, setDelayData] = useState<RetardData[]>([]);
  const [airData, setAirData] = useState<PollutionData[]>([]);
  const [predRetard, setPredRetard] = useState<PredictionRetard | null>(null);
  const [predPoll, setPredPoll] = useState<PredictionPollution | null>(null);
  const [cluster, setCluster] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!nom) return;
    const start = '2020-01-01', end = '2030-12-31';
    Promise.all([
      fetchPollution(nom, start, end).catch(() => []),
      fetchRetards(nom).catch(() => []),
      fetchAirQuality(nom, start, end).catch(() => []),
      fetchPredictionRetards(nom).then(r => r.predictions[0] || null).catch(() => null),
      fetchPredictionPollution(nom).then(r => r.predictions[0] || null).catch(() => null),
      fetchVilleCluster(nom).catch(() => null),
    ]).then(([w, d, a, pr, pp, c]) => {
      setWeatherData(w); setDelayData(d); setAirData(a);
      setPredRetard(pr); setPredPoll(pp); setCluster(c);
      setLoading(false);
    });
  }, [nom]);

  // Air quality chart data (last 30 points)
  const aqData = airData.slice(-60).map(d => ({
    date: d.date, NO2: d.no2, PM10: d.pm10, 'PM2.5': d.pm2_5,
  }));

  return (
    <Layout>
      <div className="fade-in" style={{ display: 'flex', flexDirection: 'column', gap: '28px' }}>
        <header style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <button onClick={() => navigate('/')} style={{
            background: 'var(--bg-card)', border: '1px solid var(--border-color)',
            color: '#fff', padding: '10px', borderRadius: '10px', cursor: 'pointer',
            display: 'flex', alignItems: 'center', justifyContent: 'center'
          }}>
            <ArrowLeft size={20} />
          </button>
          <div>
            <h2 style={{ fontSize: '1.875rem', fontWeight: 700, margin: '0 0 4px 0' }}>{nom}</h2>
            <p style={{ color: 'var(--text-muted)', margin: 0, display: 'flex', alignItems: 'center', gap: '8px' }}>
              <MapPin size={14} /> Analyse détaillée
              {cluster?.cluster_profile && (
                <span className="badge badge-info" style={{ marginLeft: '8px' }}>
                  {cluster.cluster_profile.name}
                </span>
              )}
            </p>
          </div>
        </header>

        {/* ML Prediction Cards */}
        {(predRetard || predPoll) && (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '20px' }}>
            {predRetard && (
              <div className="glass-panel" style={{ padding: '22px', '--card-accent': 'var(--accent-blue)' } as React.CSSProperties}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '10px' }}>
                  <Train size={20} color="var(--accent-blue)" />
                  <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>Retard prédit (mois prochain)</span>
                </div>
                <div className="metric-value" style={{ color: 'var(--accent-blue)' }}>{predRetard.taux_retard_predit}%</div>
                <span className="badge badge-info" style={{ marginTop: '8px' }}>{predRetard.confiance}</span>
              </div>
            )}
            {predPoll && (
              <div className="glass-panel" style={{ padding: '22px', '--card-accent': 'var(--accent-purple)' } as React.CSSProperties}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '10px' }}>
                  <Wind size={20} color="var(--accent-purple)" />
                  <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>NO2 prédit (demain)</span>
                </div>
                <div className="metric-value" style={{ color: 'var(--accent-purple)' }}>{predPoll.no2_predit} µg/m³</div>
                <span className="badge badge-purple" style={{ marginTop: '8px' }}>{predPoll.confiance}</span>
              </div>
            )}
            {cluster?.similar_cities && cluster.similar_cities.length > 0 && (
              <div className="glass-panel" style={{ padding: '22px', '--card-accent': 'var(--accent-emerald)' } as React.CSSProperties}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '10px' }}>
                  <MapPin size={20} color="var(--accent-emerald)" />
                  <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>Villes similaires</span>
                </div>
                <div style={{ fontSize: '1.1rem', fontWeight: 600 }}>{cluster.similar_cities.join(', ')}</div>
                <span className="badge badge-success" style={{ marginTop: '8px' }}>{cluster.cluster_profile.name}</span>
              </div>
            )}
          </div>
        )}

        {loading ? (
          <div className="loading-spinner">Chargement des données de {nom}...</div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
            <DelayChart data={delayData} />
            <WeatherChart data={weatherData} />

            {/* Air Quality Chart */}
            {aqData.length > 0 && (
              <div className="glass-panel-static chart-container">
                <h3 style={{ fontSize: '1.125rem', marginBottom: '20px', fontWeight: 600 }}>
                  🌫️ Qualité de l'Air (NO2, PM10, PM2.5)
                </h3>
                <ResponsiveContainer width="100%" height={320}>
                  <AreaChart data={aqData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                    <defs>
                      <linearGradient id="gNO2" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="var(--accent-purple)" stopOpacity={0.3} />
                        <stop offset="95%" stopColor="var(--accent-purple)" stopOpacity={0} />
                      </linearGradient>
                      <linearGradient id="gPM10" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="var(--warning)" stopOpacity={0.3} />
                        <stop offset="95%" stopColor="var(--warning)" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <XAxis dataKey="date" stroke="var(--text-muted)" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} />
                    <YAxis stroke="var(--text-muted)" tick={{ fill: 'var(--text-muted)' }} />
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" vertical={false} />
                    <Tooltip contentStyle={{ backgroundColor: 'var(--bg-dark)', borderColor: 'var(--border-color)', borderRadius: '10px' }} />
                    <Area type="monotone" dataKey="NO2" stroke="var(--accent-purple)" fill="url(#gNO2)" strokeWidth={2} />
                    <Area type="monotone" dataKey="PM10" stroke="var(--warning)" fill="url(#gPM10)" strokeWidth={2} />
                    <Area type="monotone" dataKey="PM2.5" stroke="var(--accent-pink)" fill="transparent" strokeWidth={1.5} strokeDasharray="4 4" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>
        )}
      </div>
    </Layout>
  );
};
