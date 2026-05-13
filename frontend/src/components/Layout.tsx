import React, { ReactNode } from 'react';
import { NavLink } from 'react-router-dom';
import { LayoutDashboard, Map, BarChart3, Brain, GitCompare, Activity } from 'lucide-react';

interface LayoutProps {
  children: ReactNode;
}

const navItems = [
  { section: 'Navigation' },
  { to: '/', icon: LayoutDashboard, label: 'Tableau de Bord' },
  { to: '/map', icon: Map, label: 'Carte Interactive' },
  { section: 'Analyse' },
  { to: '/indicateurs', icon: BarChart3, label: 'Indicateurs' },
  { to: '/prediction', icon: Brain, label: 'Prédiction ML' },
  { to: '/comparateur', icon: GitCompare, label: 'Comparateur' },
];

export const Layout: React.FC<LayoutProps> = ({ children }) => {
  return (
    <div style={{ display: 'flex', minHeight: '100vh', backgroundColor: 'var(--bg-dark)' }}>
      {/* Sidebar */}
      <aside className="sidebar">
        <div className="sidebar-logo">
          <h1>
            <Activity size={22} />
            SmartCity
          </h1>
          <p>Dashboard National</p>
        </div>

        <nav className="sidebar-nav">
          {navItems.map((item, i) => {
            if ('section' in item && !('to' in item)) {
              return <div key={i} className="sidebar-section">{item.section}</div>;
            }
            if (!('to' in item)) return null;
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
              >
                <Icon size={19} />
                {item.label}
              </NavLink>
            );
          })}
        </nav>

        <div style={{ marginTop: 'auto', padding: '16px 12px', borderTop: '1px solid var(--border-color)' }}>
          <p style={{ fontSize: '0.7rem', color: 'var(--text-dim)', lineHeight: 1.6 }}>
            Sources : SNCF Open Data, Open-Meteo, Open-Meteo Air Quality
          </p>
        </div>
      </aside>

      {/* Main Content */}
      <main style={{ flex: 1, padding: '32px', overflowY: 'auto', maxHeight: '100vh' }}>
        {children}
      </main>
    </div>
  );
};
