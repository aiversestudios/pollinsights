import { HashRouter, Link, Route, Routes } from 'react-router-dom'
import StatePage from './pages/StatePage'
import DistrictPage from './pages/DistrictPage'
import ConstituencyPage from './pages/ConstituencyPage'
import VenturesPage from './pages/VenturesPage'
import ScopePanelPage from './pages/ScopePanelPage'

export default function App() {
  return (
    <HashRouter>
      <header className="top">
        <p className="eyebrow">Telangana</p>
        <Link to="/" className="brand">Poll Insights</Link>
        <p className="lede">Booth-level aggregates only · no individual voter data</p>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<StatePage />} />
          <Route path="/ventures" element={<VenturesPage />} />
          <Route path="/issues" element={<ScopePanelPage kind="issues" />} />
          <Route path="/promises" element={<ScopePanelPage kind="promises" />} />
          <Route path="/roadmap" element={<ScopePanelPage kind="roadmap" />} />
          <Route path="/talking" element={<ScopePanelPage kind="talking" />} />
          <Route path="/jobs" element={<ScopePanelPage kind="jobs" />} />
          <Route path="/d/:slug/jobs" element={<ScopePanelPage kind="jobs" />} />
          <Route path="/d/:slug" element={<DistrictPage />} />
          <Route path="/d/:slug/ventures" element={<VenturesPage />} />
          <Route path="/ac/:ac" element={<ConstituencyPage />} />
          <Route path="/ac/:ac/t/:tab" element={<ConstituencyPage />} />
          <Route path="/ac/:ac/booth/:part" element={<ConstituencyPage />} />
          <Route path="*" element={<div className="err">Page not found. <Link to="/">Go to Telangana map</Link></div>} />
        </Routes>
      </main>
      <footer className="muted small">
        Boundaries: assembly constituencies © DataMeet (CC BY 2.5 IN), districts © datta07/INDIAN-SHAPEFILES (MIT). Basemap © CARTO, © OpenStreetMap contributors.
        Voter figures: aggregated from SIR 2026 draft rolls. News: headlines and links only (Google News RSS and publisher RSS). Jobs estimates: PLFS 2025 (MoSPI) rates × roll counts. No caste or religion data is collected or inferred.
      </footer>
    </HashRouter>
  )
}
