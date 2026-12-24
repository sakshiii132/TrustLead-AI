import { useEffect, useState } from 'react'
import { API_BASE } from '../config/api'

function OverviewDashboard() {
  const [backendStatus, setBackendStatus] = useState('checking')
  const [lastChecked, setLastChecked] = useState(null)

  useEffect(() => {
    const checkBackend = async () => {
      try {
        const response = await fetch(`${API_BASE}/health`)

        if (!response.ok) {
          throw new Error('Backend health check failed')
        }

        const data = await response.json()
        setBackendStatus(data.status)
        setLastChecked(new Date().toLocaleTimeString())
      } catch {
        setBackendStatus('offline')
        setLastChecked(new Date().toLocaleTimeString())
      }
    }

    checkBackend()
    const interval = setInterval(checkBackend, 30000)

    return () => clearInterval(interval)
  }, [])

  const features = [
    {
      title: 'Lead Intelligence',
      description: 'Analyze lead datasets, data quality, privacy and lead scores.',
      icon: '🎯',
    },
    {
      title: 'Evidence Intelligence',
      description: 'Review company claims, source reliability and conflicting information.',
      icon: '🔎',
    },
    {
      title: 'Outreach Risk',
      description: 'Manage suppression lists and prevent restricted outreach.',
      icon: '🛡️',
    },
    {
      title: 'Data Management',
      description: 'Upload and analyze structured business datasets.',
      icon: '📊',
    },
  ]

  return (
    <main className="dashboard-content">
      <header className="page-header">
        <div>
          <p className="eyebrow">WORKSPACE OVERVIEW</p>
          <h1>Welcome to TRUSTLEAD AI</h1>
          <p className="page-description">
            Your intelligent workspace for B2B lead intelligence,
            evidence verification and outreach risk management.
          </p>
        </div>

        <div className="backend-status">
          <span
            className={`status-dot ${
              backendStatus === 'healthy'
                ? 'status-online'
                : backendStatus === 'checking'
                  ? 'status-checking'
                  : 'status-offline'
            }`}
          />
          <div>
            <strong>
              {backendStatus === 'healthy'
                ? 'Backend Connected'
                : backendStatus === 'checking'
                  ? 'Checking Backend'
                  : 'Backend Offline'}
            </strong>
            <p>
              {lastChecked
                ? `Last checked at ${lastChecked}`
                : 'Connecting to FastAPI'}
            </p>
          </div>
        </div>
      </header>

      <section className="welcome-panel">
        <div>
          <p className="eyebrow">B2B INTELLIGENCE PLATFORM</p>
          <h2>Make better decisions with trusted business data.</h2>
          <p>
            Evaluate lead quality, investigate company evidence and
            reduce outreach risk from one workspace.
          </p>
        </div>
        <div className="welcome-symbol" aria-hidden="true">
          ✦
        </div>
      </section>

      <section className="section-heading">
        <div>
          <h2>Platform capabilities</h2>
          <p>Explore the core capabilities of your workspace.</p>
        </div>
      </section>

      <section className="feature-grid">
        {features.map((feature) => (
          <article className="feature-card" key={feature.title}>
            <div className="feature-icon">{feature.icon}</div>
            <h3>{feature.title}</h3>
            <p>{feature.description}</p>
          </article>
        ))}
      </section>
    </main>
  )
}

export default OverviewDashboard
