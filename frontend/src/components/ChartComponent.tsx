import React from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';

const MOCK_DATA = [
  { name: 'Jan', Paris: 40, Lyon: 35, Marseille: 28 },
  { name: 'Fév', Paris: 38, Lyon: 33, Marseille: 25 },
  { name: 'Mar', Paris: 35, Lyon: 30, Marseille: 22 },
  { name: 'Avr', Paris: 28, Lyon: 25, Marseille: 20 },
  { name: 'Mai', Paris: 25, Lyon: 20, Marseille: 18 },
  { name: 'Juin', Paris: 22, Lyon: 18, Marseille: 15 },
  { name: 'Juil', Paris: 20, Lyon: 15, Marseille: 12 },
  { name: 'Août', Paris: 18, Lyon: 14, Marseille: 10 },
  { name: 'Sep', Paris: 25, Lyon: 20, Marseille: 15 },
  { name: 'Oct', Paris: 30, Lyon: 25, Marseille: 18 },
  { name: 'Nov', Paris: 35, Lyon: 30, Marseille: 22 },
  { name: 'Déc', Paris: 42, Lyon: 38, Marseille: 30 },
];

const ChartComponent = () => {
  return (
    <ResponsiveContainer width="100%" height="100%">
      <LineChart
        data={MOCK_DATA}
        margin={{ top: 5, right: 30, left: 20, bottom: 5 }}
      >
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey="name" />
        <YAxis label={{ value: 'NO2 (µg/m³)', angle: -90, position: 'insideLeft' }} />
        <Tooltip />
        <Legend />
        <Line type="monotone" dataKey="Paris" stroke="#8884d8" activeDot={{ r: 8 }} />
        <Line type="monotone" dataKey="Lyon" stroke="#82ca9d" />
        <Line type="monotone" dataKey="Marseille" stroke="#ffc658" />
      </LineChart>
    </ResponsiveContainer>
  );
};

export default ChartComponent;
