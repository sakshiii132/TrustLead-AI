import { useEffect, useState } from 'react'
import { LayoutDashboard, Target, SearchCheck, ShieldCheck, Globe, Menu, X, ArrowLeft, PanelLeftClose, PanelLeftOpen } from 'lucide-react'
import { API_BASE } from './config/api'
import OverviewDashboard from './dashboards/OverviewDashboard'
import LeadIntelligenceDashboard from './dashboards/LeadIntelligenceDashboard'
import EvidenceDashboard from './dashboards/EvidenceDashboard'
import OutreachRiskDashboard from './dashboards/OutreachRiskDashboard'
import WebsiteIntelligenceDashboard from './dashboards/WebsiteIntelligenceDashboard'
import './App.css'

const navigation = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'leads', label: 'Lead Intelligence', icon: Target },
  { id: 'evidence', label: 'Evidence Intelligence', icon: SearchCheck },
  { id: 'outreach', label: 'Outreach Risk', icon: ShieldCheck },
  { id: 'website', label: 'Website Intelligence', icon: Globe },
]

function App() {
  const [activePage, setActivePage] = useState('overview')
  const [metrics, setMetrics] = useState({})
  const [metricsLoading, setMetricsLoading] = useState(true)
  const [menuOpen, setMenuOpen] = useState(false)
  const [sidebarHidden, setSidebarHidden] = useState(false)
  const [history, setHistory] = useState([])

  function goTo(id) {
    if (id === activePage) return
    setHistory((pages) => [...pages, activePage])
    setActivePage(id)
  }

  function goBack() {
    if (history.length === 0) return
    setActivePage(history[history.length - 1])
    setHistory((pages) => pages.slice(0, -1))
  }

  useEffect(() => {
    const controller = new AbortController()

    async function loadDashboardMetrics() {
      setMetricsLoading(true)

      try {
        const response = await fetch(
          `${API_BASE}/api/dashboard/metrics`,
          { signal: controller.signal }
        )

        if (!response.ok) {
          throw new Error(`Dashboard API returned HTTP ${response.status}`)
        }

        const payload = await response.json()
        setMetrics(payload.metrics || {})
      } catch (error) {
        if (error.name !== 'AbortError') {
          console.error('Dashboard metrics error:', error)
          setMetrics({})
        }
      } finally {
        if (!controller.signal.aborted) {
          setMetricsLoading(false)
        }
      }
    }

    loadDashboardMetrics()

    return () => controller.abort()
  }, [])

  const activeItem = navigation.find((item) => item.id === activePage)

  return (
    <div className={`app-layout ${sidebarHidden ? 'nav-hidden' : ''}`}>
      <aside className={`tl-sidebar ${menuOpen ? 'is-open' : ''}`}>
        <div className="tl-brand">
          <div className="tl-mark" aria-hidden="true">
            <ShieldCheck size={20} />
          </div>
          <div>
            <strong>TRUSTLEAD AI</strong>
            <span>INTELLIGENCE PLATFORM</span>
          </div>
          <button
            type="button"
            className="tl-close"
            title="Close sidebar"
            aria-label="Close sidebar"
            onClick={() => setSidebarHidden(true)}
          >
            <PanelLeftClose size={18} />
          </button>
          <button
            type="button"
            className="tl-toggle"
            aria-expanded={menuOpen}
            aria-label="Toggle navigation"
            onClick={() => setMenuOpen(!menuOpen)}
          >
            {menuOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>

        <div className="tl-panel">
          <div className="tl-label">Workspace</div>

          <nav className="tl-nav" aria-label="Main">
            {navigation.map(({ id, label, icon: Icon }) => (
              <button
                key={id}
                type="button"
                className={`tl-item ${activePage === id ? 'active' : ''}`}
                aria-current={activePage === id ? 'page' : undefined}
                onClick={() => {
                  goTo(id)
                  setMenuOpen(false)
                }}
              >
                <Icon size={18} aria-hidden="true" />
                <span>{label}</span>
              </button>
            ))}
          </nav>

          <div className="tl-profile">
            <div className="tl-avatar">TL</div>
            <div>
              <strong>Workspace Admin</strong>
              <span>Administrator</span>
            </div>
          </div>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            {sidebarHidden && (
              <button
                type="button"
                className="back-button tl-reopen"
                title="Open sidebar"
                aria-label="Open sidebar"
                onClick={() => setSidebarHidden(false)}
              >
                <PanelLeftOpen size={16} />
              </button>
            )}

            {history.length > 0 && (
              <button type="button" className="back-button" onClick={goBack}>
                <ArrowLeft size={16} aria-hidden="true" />
                Back
              </button>
            )}

            <div className="breadcrumb">
              Workspace <span>/</span> {activeItem?.label || 'Overview'}
            </div>
          </div>

          <div className="topbar-right">
            <span className="environment-label">LOCAL ENVIRONMENT</span>
            <div className="user-avatar">A</div>
          </div>
        </header>

        {activePage === 'overview' && (
          <OverviewDashboard
            metrics={metrics}
            metricsLoading={metricsLoading}
            onNavigate={(id) => goTo(id === 'lead' ? 'leads' : id)}
          />
        )}

        {activePage === 'leads' && <LeadIntelligenceDashboard />}
        {activePage === 'evidence' && <EvidenceDashboard />}
        {activePage === 'outreach' && <OutreachRiskDashboard />}
        {activePage === 'website' && <WebsiteIntelligenceDashboard />}
      </div>
    </div>
  )
}

export default App
