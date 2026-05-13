import React from 'react';
import { Layout } from '../components/Layout';
import { CityMap } from '../components/Map';

export const MapPage: React.FC = () => {
  return (
    <Layout>
      <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
        <header>
          <h2 style={{ fontSize: '1.875rem', fontWeight: 700, margin: '0 0 8px 0' }}>Carte Interactive Nationale</h2>
          <p style={{ color: 'var(--text-muted)', margin: 0 }}>Sélectionnez une ville pour voir ses indicateurs détaillés.</p>
        </header>
        <CityMap />
      </div>
    </Layout>
  );
};
