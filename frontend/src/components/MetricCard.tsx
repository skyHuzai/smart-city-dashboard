import React from 'react';

interface MetricCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: React.ReactNode;
  trend?: 'up' | 'down' | 'neutral';
  trendValue?: string;
  color?: string;
}

export const MetricCard: React.FC<MetricCardProps> = ({ 
  title, value, subtitle, icon, trend, trendValue, color = 'var(--accent-blue)' 
}) => {
  return (
    <div className="glass-panel" style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <h3 style={{ fontSize: '0.875rem', color: 'var(--text-muted)', fontWeight: 500, margin: 0 }}>{title}</h3>
          <div style={{ fontSize: '2rem', fontWeight: 700, margin: '8px 0 4px 0', color: '#fff' }}>{value}</div>
          {subtitle && <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', margin: 0 }}>{subtitle}</p>}
        </div>
        <div style={{ 
          width: '48px', height: '48px', 
          borderRadius: '12px', 
          backgroundColor: `${color}20`, 
          color: color,
          display: 'flex', alignItems: 'center', justifyContent: 'center'
        }}>
          {icon}
        </div>
      </div>
      
      {trend && (
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.875rem' }}>
          <span style={{ 
            color: trend === 'up' ? 'var(--danger)' : (trend === 'down' ? 'var(--success)' : 'var(--text-muted)'),
            fontWeight: 600,
            display: 'flex', alignItems: 'center'
          }}>
            {trend === 'up' ? '↑' : (trend === 'down' ? '↓' : '→')} {trendValue}
          </span>
          <span style={{ color: 'var(--text-muted)' }}>vs mois dernier</span>
        </div>
      )}
    </div>
  );
};
