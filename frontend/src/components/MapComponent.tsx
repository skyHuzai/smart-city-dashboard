import React from 'react';
import { MapContainer, TileLayer, CircleMarker, Popup } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';

const MOCK_DATA = [
  { city: 'Paris', lat: 48.8566, lon: 2.3522, score: 75 },
  { city: 'Lyon', lat: 45.7578, lon: 4.8320, score: 82 },
  { city: 'Marseille', lat: 43.2965, lon: 5.3698, score: 68 },
  { city: 'Bordeaux', lat: 44.8378, lon: -0.5792, score: 88 },
];

const MapComponent = () => {
  return (
    <MapContainer center={[46.603354, 1.888334]} zoom={6} style={{ height: '100%', width: '100%', borderRadius: '8px' }}>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      {MOCK_DATA.map((data, index) => (
        <CircleMarker 
          key={index} 
          center={[data.lat, data.lon]} 
          radius={12}
          fillOpacity={0.8}
          color={data.score > 80 ? 'green' : data.score > 70 ? 'orange' : 'red'}
        >
          <Popup>
            <strong>{data.city}</strong><br/>
            Score QVT: {data.score}/100
          </Popup>
        </CircleMarker>
      ))}
    </MapContainer>
  );
};

export default MapComponent;
