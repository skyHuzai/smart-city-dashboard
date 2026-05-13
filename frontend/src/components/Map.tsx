import React, { useEffect, useState } from 'react';
import { MapContainer, TileLayer, CircleMarker, Popup } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import { Ville, fetchVilles } from '../services/api';
import { useNavigate } from 'react-router-dom';

export const CityMap: React.FC = () => {
  const [villes, setVilles] = useState<Ville[]>([]);
  const navigate = useNavigate();

  useEffect(() => {
    fetchVilles().then(setVilles).catch(console.error);
  }, []);

  return (
    <div className="glass-panel" style={{ height: '500px', width: '100%', overflow: 'hidden' }}>
      <MapContainer 
        center={[46.603354, 1.888334]} 
        zoom={6} 
        scrollWheelZoom={false}
        style={{ height: '100%', width: '100%', backgroundColor: '#1e293b' }}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
        />
        {villes.map((ville) => (
          <CircleMarker 
            key={ville.id} 
            center={[ville.lat, ville.lon]}
            radius={8}
            pathOptions={{ color: 'var(--accent-cyan)', fillColor: 'var(--accent-cyan)', fillOpacity: 0.7 }}
            eventHandlers={{
              click: () => {
                navigate(`/city/${ville.nom}`);
              },
            }}
          >
            <Popup className="dark-popup">
              <div style={{ textAlign: 'center' }}>
                <strong style={{ fontSize: '1rem', color: 'var(--accent-cyan)' }}>{ville.nom}</strong>
                <p style={{ margin: '4px 0', color: 'var(--text-muted)' }}>{ville.region}</p>
                <p style={{ margin: '0' }}>Pop: {ville.population.toLocaleString()}</p>
                <button 
                  onClick={() => navigate(`/city/${ville.nom}`)}
                  style={{
                    marginTop: '8px',
                    padding: '4px 12px',
                    background: 'var(--accent-blue)',
                    color: '#fff',
                    border: 'none',
                    borderRadius: '4px',
                    cursor: 'pointer'
                  }}
                >
                  Voir détails
                </button>
              </div>
            </Popup>
          </CircleMarker>
        ))}
      </MapContainer>
    </div>
  );
};
