import { useCallback, useEffect, useState } from 'react'
import { Target, SearchCheck, ShieldCheck, Globe, RefreshCw } from 'lucide-react'
import { API_BASE } from '../config/api'
import './OverviewDashboard.css'

const CAPABILITIES = [
  { id: 'lead', title: 'Lead Intelligence', icon: Target,
    text: 'Discover, evaluate and prioritize high-value B2B leads using intelligent scoring and data quality analysis.',
    more: 'Upload a CSV or XLSX, check data quality, run privacy analysis and score leads.' },
  { id: 'evidence', title: 'Evidence Intelligence', icon: SearchCheck,
    text: 'Investigate company information, evaluate source reliability and identify conflicting business evidence.',
    more: 'Analyze claims, resolve conflicts, review history and export JSON or CSV.' },
  { id: 'outreach', title: 'Outreach Risk', icon: ShieldCheck,
    text: 'Identify suppression risks, manage restricted contacts and maintain responsible outreach operations.',
    more: 'Manage suppression and outreach history. These are risk controls, not a guarantee of legal compliance.' },
  { id: 'website', title: 'Website Intelligence', icon: Globe,
    text: 'Extract publicly available company intelligence from websites with source attribution and verification controls.',
    more: 'No website extraction endpoint is listed in your API yet.' },
]

const METRICS = [
  ['totalLeads', 'Uploaded lead records'], ['analyzedCompanies', 'Companies with evidence'],
  ['evidenceRecords', 'Evidence records'], ['dataQuality', 'Latest data completeness (%)'],
  ['websiteScans', 'Website scan history'], ['riskAlerts', 'Active suppressions'],
]

const canAnimate = () =>
  window.matchMedia('(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)').matches

// Writes the pointer position to CSS variables; no React re-renders.
function track(event) {
  if (!canAnimate()) return
  const el = event.currentTarget
  const box = el.getBoundingClientRect()
  const x = event.clientX - box.left
  const y = event.clientY - box.top
  el.style.setProperty('--x', `${x}px`)
  el.style.setProperty('--y', `${y}px`)
  el.style.setProperty('--dx', (x / box.width - 0.5).toFixed(3))
  el.style.setProperty('--dy', (y / box.height - 0.5).toFixed(3))
}

function release(event) {
  event.currentTarget.style.setProperty('--dx', 0)
  event.currentTarget.style.setProperty('--dy', 0)
}

function Counter({ value }) {
  const [shown, setShown] = useState(0)
  useEffect(() => {
    if (!canAnimate()) return setShown(value)
    let frame
    const start = performance.now()
    const step = (now) => {
      const t = Math.min(Math.max((now - start) / 900, 0), 1)
      setShown(t === 1 ? value : Math.round(value * t))
      if (t < 1) frame = requestAnimationFrame(step)
    }
    frame = requestAnimationFrame(step)
    return () => cancelAnimationFrame(frame)
  }, [value])
  return shown.toLocaleString()
}

function OverviewDashboard({ onNavigate, metrics = {}, metricsLoading = false }) {
  const [backendStatus, setBackendStatus] = useState('checking')
  const [lastChecked, setLastChecked] = useState(null)
  const [open, setOpen] = useState(null)

  const checkBackend = useCallback(async () => {
    try {
      const response = await fetch(`${API_BASE}/health`)
      if (!response.ok) throw new Error('Backend health check failed')
      const data = await response.json()
      setBackendStatus(data.status)
    } catch {
      setBackendStatus('offline')
    }
    setLastChecked(new Date().toLocaleTimeString())
  }, [])

  useEffect(() => {
    checkBackend()
    const interval = setInterval(checkBackend, 30000)
    return () => clearInterval(interval)
  }, [checkBackend])

  const online = backendStatus === 'healthy'
  const label = online ? 'Backend connected'
    : backendStatus === 'checking' ? 'Checking backend' : 'Backend offline'

  const scrollTo = (id) => document.getElementById(id)?.scrollIntoView({
    behavior: canAnimate() ? 'smooth' : 'auto',
  })

  return (
    <main className="dashboard-content ov" onPointerMove={track}>
      <section className="ov-hero">
        <div className="ov-status" role="status">
          <span className={`ov-dot ${online ? 'on' : backendStatus === 'checking' ? 'wait' : 'off'}`} />
          <strong>{label}</strong>
          <span>{lastChecked ? `Checked ${lastChecked}` : 'Connecting'}</span>
          <button type="button" onClick={checkBackend} title="Check again" aria-label="Check backend again">
            <RefreshCw size={14} />
          </button>
        </div>
        <h1>Intelligence That Drives Better Business Decisions.</h1>
        <p>Your intelligent workspace for B2B lead discovery, company intelligence,
          evidence verification and acquisition opportunity analysis.</p>
        <div className="ov-actions">
          <button type="button" className="ov-btn primary" onPointerMove={track} onPointerLeave={release}
            onClick={() => scrollTo('ov-capabilities')}>Explore Intelligence</button>
          <button type="button" className="ov-btn" onPointerMove={track} onPointerLeave={release}
            onClick={() => scrollTo('ov-insights')}>View Platform Insights</button>
        </div>
        <small>Workspace API: {API_BASE || 'same origin'}</small>
      </section>

      <h2 id="ov-capabilities">Platform capabilities</h2>
      <div className="ov-grid">
        {CAPABILITIES.map(({ id, title, icon: Icon, text, more }, i) => (
          <article key={id} className="ov-card" style={{ '--i': i }}
            onPointerMove={track} onPointerLeave={release}>
            <span className="ov-num">{String(i + 1).padStart(2, '0')}</span>
            <Icon className="ov-icon" size={30} aria-hidden="true" />
            <h3>{title}</h3>
            <p>{text}</p>
            {open === id && <p className="ov-more">{more}</p>}
            <div className="ov-actions">
              <button type="button" aria-expanded={open === id}
                onClick={() => setOpen(open === id ? null : id)}>
                {open === id ? 'Hide details' : 'Show details'}
              </button>
              {onNavigate && id !== 'website' && (
                <button type="button" onClick={() => onNavigate(id)}>Open {title}</button>
              )}
            </div>
          </article>
        ))}
      </div>

      <h2 id="ov-insights">Intelligence analytics</h2>
      <dl className="ov-metrics" aria-busy={metricsLoading}>
        {METRICS.map(([key, name]) => (
          <div key={key}>
            <dt>{name}</dt>
            <dd>
              {metricsLoading ? <span className="ov-skeleton" />
                : Number.isFinite(metrics[key]) ? <Counter value={metrics[key]} />
                : <>--<small>Not available</small></>}
            </dd>
          </div>
        ))}
      </dl>
    </main>
  )
}

export default OverviewDashboard