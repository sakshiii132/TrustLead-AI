import { useEffect, useState } from 'react'
import { Check, Circle, Server } from 'lucide-react'
import { API_BASE } from '../config/api'
import './LeadProgress.css'

function LeadProgress({ hasFile, uploaded, analyzed }) {
  const [backendOnline, setBackendOnline] = useState(false)
  const [checking, setChecking] = useState(true)

  useEffect(() => {
    let active = true

    const checkBackend = async () => {
      try {
        const response = await fetch(`${API_BASE}/health`)
        if (active) setBackendOnline(response.ok)
      } catch {
        if (active) setBackendOnline(false)
      } finally {
        if (active) setChecking(false)
      }
    }

    checkBackend()
    const interval = setInterval(checkBackend, 15000)

    return () => {
      active = false
      clearInterval(interval)
    }
  }, [])

  const steps = [
    { label: 'Choose file', done: hasFile },
    { label: 'Upload dataset', done: uploaded },
    { label: 'Run analysis', done: analyzed }
  ]

  return (
    <div className="lead-progress">
      <div className={`lead-backend-status ${checking ? 'checking' : backendOnline ? 'online' : 'offline'}`}>
        <Server size={15} aria-hidden="true" />
        <span className="lead-status-dot" />
        {checking ? 'Checking backend...' : backendOnline ? 'Backend online' : 'Backend offline'}
      </div>

      <div className="lead-progress-steps">
        {steps.map((step, index) => (
          <div
            className={`lead-progress-step ${step.done ? 'completed' : ''}`}
            key={step.label}
          >
            <span className="lead-step-icon">
              {step.done ? <Check size={13} /> : <Circle size={13} />}
            </span>
            <span>{step.label}</span>
            {index < steps.length - 1 && <span className="lead-step-line" />}
          </div>
        ))}
      </div>
    </div>
  )
}

export default LeadProgress
