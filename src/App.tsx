import { lazy, Suspense } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { ApiKeyModal } from './components/ApiKeyModal';

const PortfolioPage = lazy(() => import('./pages/PortfolioPage'));
const CommandCenterPage = lazy(() => import('./pages/CommandCenterPage'));
const BrainHubPage = lazy(() => import('./pages/BrainHubPage'));
const DesignStudioPage = lazy(() => import('./pages/DesignStudioPage'));
const OrbitalSwarmPage = lazy(() => import('./pages/OrbitalSwarmPage'));
const LuffyStudioPage = lazy(() => import('./pages/LuffyStudioPage'));

function RouteLoader() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-[#060912] font-mono text-xs text-slate-400">
      Loading FALTU interface…
    </div>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <ApiKeyModal />
      <Suspense fallback={<RouteLoader />}>
        <Routes>
          <Route path="/" element={<PortfolioPage />} />
          <Route path="/command-center" element={<CommandCenterPage />} />
          <Route path="/brain" element={<BrainHubPage />} />
          <Route path="/studio" element={<DesignStudioPage />} />
          <Route path="/orbital" element={<OrbitalSwarmPage />} />
          <Route path="/3d" element={<OrbitalSwarmPage />} />
          <Route path="/luffy" element={<LuffyStudioPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}

export default App;
