import { useState } from 'react'
import OverviewDashboard from './dashboards/OverviewDashboard'
import LeadIntelligenceDashboard from './dashboards/LeadIntelligenceDashboard'
import EvidenceDashboard from './dashboards/EvidenceDashboard'
import OutreachRiskDashboard from './dashboards/OutreachRiskDashboard'
import WebsiteIntelligenceDashboard from './dashboards/WebsiteIntelligenceDashboard'
import './App.css'

const navigation = [
  { id: 'overview', label: 'Overview', icon: '▦' },
  { id: 'leads', label: 'Lead Intelligence', icon: '◎' },
  { id: 'evidence', label: 'Evidence Intelligence', icon: '⌕' },
  { id: 'outreach', label: 'Outreach Risk', icon: '⬡' },
  { id: 'website', label: 'Website Intelligence', icon: '◎' },
]

function App() {
  const [activePage, setActivePage] = useState('overview')
  const activeItem = navigation.find((item) => item.id === activePage)

  return (
    <div className="app-layout">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">T</div>
          <div>
            <h2>TRUSTLEAD</h2>
            <span>INTELLIGENCE PLATFORM</span>
          </div>
        </div>

        <div className="workspace-label">WORKSPACE</div>

        <nav className="sidebar-navigation">
          {navigation.map((item) => (
            <button
              key={item.id}
              type="button"
              className={`nav-item ${activePage === item.id ? 'active' : ''}`}
              onClick={() => setActivePage(item.id)}
            >
              <span className="nav-icon">{item.icon}</span>
              <span>{item.label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="profile-avatar">TL</div>
          <div>
            <strong>Workspace Admin</strong>
            <span>Administrator</span>
          </div>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="breadcrumb">
            Workspace <span>/</span> {activeItem.label}
          </div>
          <div className="topbar-right">
            <span className="environment-label">LOCAL ENVIRONMENT</span>
            <div className="user-avatar">A</div>
          </div>
        </header>

        {activePage === 'overview' && <OverviewDashboard />}

        {activePage === 'leads' && <LeadIntelligenceDashboard />}

        {activePage === 'evidence' && <EvidenceDashboard />}

        {activePage === 'outreach' && <OutreachRiskDashboard />}

        {activePage === 'website' && <WebsiteIntelligenceDashboard />}
      </div>
    </div>
  )
}

export default App
