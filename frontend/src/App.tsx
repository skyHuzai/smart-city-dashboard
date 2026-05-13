import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { Dashboard } from './pages/Dashboard';
import { CityDetails } from './pages/CityDetails';
import { MapPage } from './pages/MapPage';
import { IndicateursPage } from './pages/IndicateursPage';
import { PredictionPage } from './pages/PredictionPage';
import { ComparatorPage } from './pages/ComparatorPage';
import './index.css';

function App() {
  return (
    <Router>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/map" element={<MapPage />} />
        <Route path="/city/:nom" element={<CityDetails />} />
        <Route path="/indicateurs" element={<IndicateursPage />} />
        <Route path="/prediction" element={<PredictionPage />} />
        <Route path="/comparateur" element={<ComparatorPage />} />
      </Routes>
    </Router>
  );
}

export default App;
