import { useEffect, useState } from 'react'
import './EvidenceDashboard.css'

import { API_BASE } from '../config/api'

const createRecord = (id) => ({
  id,
  company: '',
  field: '',
  value: '',
  source: '',
  source_type: 'official_website',
  source_url: '',
  checked_at: new Date().toISOString().slice(0, 10),
})

const sourceTypes = [
  { value: 'regulatory_filing', label: 'Regulatory filing' },
  { value: 'official_website', label: 'Official website' },
  { value: 'customer_crm', label: 'Customer CRM' },
  { value: 'third_party_directory', label: 'Third-party directory' },
  { value: 'unknown', label: 'Unknown source' },
]

function formatDate(value) {
  if (!value) return 'Not provided'
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : date.toLocaleDateString()
}

function EvidenceDashboard() {
  const [records, setRecords] = useState([createRecord(1)])
  const [nextId, setNextId] = useState(2)
  const [report, setReport] = useState(null)
  const [savedEvidence, setSavedEvidence] = useState([])
  const [history, setHistory] = useState([])
  const [companyFilter, setCompanyFilter] = useState('')
  const [reviewer, setReviewer] = useState('Workspace Admin')
  const [selectedValues, setSelectedValues] = useState({})
  const [resolutionReasons, setResolutionReasons] = useState({})
  const [loading, setLoading] = useState(false)
  const [historyLoading, setHistoryLoading] = useState(false)
  const [resolvingKey, setResolvingKey] = useState('')
  const [message, setMessage] = useState(null)
  const [sharedDataset, setSharedDataset] = useState(null)
  const [datasetLoading, setDatasetLoading] = useState(false)
  const [datasetAnalyzing, setDatasetAnalyzing] = useState(false)

  const updateRecord = (id, field, value) => {
    setRecords((current) =>
      current.map((record) =>
        record.id === id ? { ...record, [field]: value } : record
      )
    )
  }

  const addRecord = () => {
    setRecords((current) => [...current, createRecord(nextId)])
    setNextId((current) => current + 1)
  }

  const removeRecord = (id) => {
    setRecords((current) => current.filter((record) => record.id !== id))
  }

  const loadSavedData = async () => {
    setHistoryLoading(true)

    try {
      const [exportResponse, historyResponse] = await Promise.all([
        fetch(`${API_BASE}/api/evidence/export/json`),
        fetch(`${API_BASE}/api/evidence/history`),
      ])

      if (exportResponse.ok) {
        const data = await exportResponse.json()
        setSavedEvidence(data.evidence || [])
      }

      if (historyResponse.ok) {
        const data = await historyResponse.json()
        setHistory(data.history || [])
      }
    } catch {
      setMessage({
        type: 'error',
        text: 'Could not load saved evidence. Check that the FastAPI backend is running.',
      })
    } finally {
      setHistoryLoading(false)
    }
  }

  const loadSharedDataset = async () => {
    const datasetId = window.localStorage.getItem(
      'trustlead_active_dataset_id'
    )

    if (!datasetId) {
      setSharedDataset(null)
      return
    }

    setDatasetLoading(true)

    try {
      const response = await fetch(
        `${API_BASE}/api/datasets/${encodeURIComponent(datasetId)}`
      )
      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Unable to retrieve the shared dataset.')
      }

      setSharedDataset(data)
    } catch (error) {
      setMessage({
        type: 'error',
        text: error.message || 'Could not load the shared dataset.',
      })
    } finally {
      setDatasetLoading(false)
    }
  }

  useEffect(() => {
    Promise.resolve().then(() => {
      loadSavedData()
      loadSharedDataset()
    })
  }, [])

  const analyzeSharedDataset = async () => {
    const datasetId = sharedDataset?.dataset?.dataset_id

    if (!datasetId) {
      setMessage({
        type: 'error',
        text: 'No shared dataset is available. Upload a dataset in Lead Intelligence first.',
      })
      return
    }

    setDatasetAnalyzing(true)
    setMessage(null)

    try {
      const response = await fetch(
        `${API_BASE}/api/evidence/dataset/${encodeURIComponent(datasetId)}/analyze`,
        { method: 'POST' }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Shared dataset analysis failed.')
      }

      setReport(data.report || null)
      setMessage({
        type: 'success',
        text: `Analysis completed for ${data.filename}. Processed ${data.companies_processed} companies and generated ${data.evidence_claims} evidence claims.`,
      })

      await loadSavedData()
    } catch (error) {
      setMessage({
        type: 'error',
        text: error.message || 'Unable to analyze the shared dataset.',
      })
    } finally {
      setDatasetAnalyzing(false)
    }
  }

  const analyzeEvidence = async (event) => {
    event.preventDefault()
    setMessage(null)

    const validRecords = records.filter(
      (record) =>
        record.company.trim() &&
        record.field.trim() &&
        record.value.trim() &&
        record.source.trim()
    )

    if (validRecords.length === 0) {
      setMessage({
        type: 'error',
        text: 'Add at least one complete evidence record before analysis.',
      })
      return
    }

    const payload = validRecords.map((record) => ({
      company: record.company.trim(),
      field: record.field.trim(),
      value: record.value.trim(),
      source: record.source.trim(),
      source_type: record.source_type,
      source_url: record.source_url.trim() || null,
      checked_at: record.checked_at || null,
    }))

    setLoading(true)

    try {
      const response = await fetch(`${API_BASE}/api/evidence/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ records: payload }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Evidence analysis failed.')
      }

      setReport(data.report)
      setMessage({
        type: 'success',
        text: `Evidence analysis completed. ${data.saved_records} records saved successfully.`,
      })

      await loadSavedData()
    } catch (error) {
      setMessage({
        type: 'error',
        text: error.message || 'Unable to analyze evidence.',
      })
    } finally {
      setLoading(false)
    }
  }

  const resolveConflict = async (item) => {
    const key = `${item.company}::${item.field}`
    const selectedValue = selectedValues[key] ??
      item.claims?.[0]?.value ?? ''

    if (!selectedValue.trim()) {
      setMessage({ type: 'error', text: 'Select a value to resolve this conflict.' })
      return
    }

    if (!reviewer.trim()) {
      setMessage({ type: 'error', text: 'Enter the reviewer name.' })
      return
    }

    setResolvingKey(key)
    setMessage(null)

    try {
      const response = await fetch(`${API_BASE}/api/evidence/resolve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          company: item.company,
          field: item.field,
          selected_value: selectedValue,
          reviewer: reviewer.trim(),
          reason: resolutionReasons[key]?.trim() || null,
        }),
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Could not save conflict resolution.')
      }

      setMessage({
        type: 'success',
        text: `Resolution saved for ${item.company} — ${item.field}.`,
      })

      await loadSavedData()
    } catch (error) {
      setMessage({
        type: 'error',
        text: error.message || 'Conflict resolution failed.',
      })
    } finally {
      setResolvingKey('')
    }
  }

  const exportReport = (format) => {
    const params = new URLSearchParams()
    if (companyFilter.trim()) {
      params.set('company', companyFilter.trim())
    }

    const query = params.toString()
    const url = `${API_BASE}/api/evidence/export/${format}${query ? `?${query}` : ''}`
    window.location.assign(url)
  }

  const result = report || {}
  const results = result.results || []
  const consistent = result.consistent || []
  const insufficient = result.insufficient_evidence || []
  const requiresReview = result.requires_review || []

  return (
    <main className="evidence-dashboard">
      <header className="evidence-header">
        <div>
          <p className="evidence-tag">INTELLIGENCE / EVIDENCE MANAGEMENT</p>
          <h1>Evidence Intelligence</h1>
          <p className="evidence-description">
            Compare company claims across independent sources, identify
            conflicting information and maintain a traceable evidence record.
          </p>
        </div>
      </header>

      {message && (
        <div className={`evidence-alert ${message.type}`} role="status">
          {message.text}
        </div>
      )}

      <section className="evidence-panel">
        <div className="evidence-toolbar">
          <div>
            <h2>Shared lead dataset</h2>
            <p className="evidence-panel-description">
              Analyze the dataset already uploaded in Lead Intelligence.
              No second upload is required.
            </p>
          </div>
          <button
            type="button"
            className="evidence-button secondary"
            onClick={loadSharedDataset}
            disabled={datasetLoading || datasetAnalyzing}
          >
            {datasetLoading ? 'Loading...' : 'Refresh dataset'}
          </button>
        </div>

        {datasetLoading ? (
          <div className="evidence-empty">Loading shared dataset...</div>
        ) : sharedDataset?.dataset ? (
          <div className="evidence-result-card">
            <h3>{sharedDataset.dataset.filename}</h3>
            <p>
              {sharedDataset.dataset.total_records} records ?{' '}
              {sharedDataset.dataset.total_columns} columns
            </p>
            <p className="evidence-panel-description">
              Dataset ID: {sharedDataset.dataset.dataset_id}
            </p>
            <button
              type="button"
              className="evidence-button primary"
              onClick={analyzeSharedDataset}
              disabled={datasetAnalyzing}
            >
              {datasetAnalyzing ? 'Analyzing dataset...' : 'Analyze shared dataset'}
            </button>
          </div>
        ) : (
          <div className="evidence-empty">
            No shared dataset found. Upload a CSV or XLSX file in Lead Intelligence first.
          </div>
        )}
      </section>

      <section className="evidence-panel">
        <h2>Submit company evidence</h2>
        <p className="evidence-panel-description">
          Add one or more claims. Claims about the same company and field
          will be compared during analysis.
        </p>

        <form onSubmit={analyzeEvidence}>
          {records.map((record, index) => (
            <div className="evidence-record-card" key={record.id}>
              <div className="evidence-record-card-header">
                <strong>Evidence record {index + 1}</strong>
                {records.length > 1 && (
                  <button
                    type="button"
                    className="evidence-remove-button"
                    onClick={() => removeRecord(record.id)}
                  >
                    Remove record
                  </button>
                )}
              </div>

              <div className="evidence-form-grid">
                <div className="evidence-field">
                  <label htmlFor={`company-${record.id}`}>Company *</label>
                  <input
                    id={`company-${record.id}`}
                    value={record.company}
                    onChange={(event) =>
                      updateRecord(record.id, 'company', event.target.value)
                    }
                    placeholder="e.g. AlphaTech"
                    maxLength={200}
                    required
                  />
                </div>

                <div className="evidence-field">
                  <label htmlFor={`field-${record.id}`}>Claim field *</label>
                  <input
                    id={`field-${record.id}`}
                    value={record.field}
                    onChange={(event) =>
                      updateRecord(record.id, 'field', event.target.value)
                    }
                    placeholder="e.g. employees, revenue, headquarters"
                    maxLength={100}
                    required
                  />
                </div>

                <div className="evidence-field">
                  <label htmlFor={`value-${record.id}`}>Claim value *</label>
                  <input
                    id={`value-${record.id}`}
                    value={record.value}
                    onChange={(event) =>
                      updateRecord(record.id, 'value', event.target.value)
                    }
                    placeholder="e.g. 250 employees"
                    maxLength={500}
                    required
                  />
                </div>

                <div className="evidence-field">
                  <label htmlFor={`source-${record.id}`}>Source name *</label>
                  <input
                    id={`source-${record.id}`}
                    value={record.source}
                    onChange={(event) =>
                      updateRecord(record.id, 'source', event.target.value)
                    }
                    placeholder="e.g. Company website"
                    maxLength={200}
                    required
                  />
                </div>

                <div className="evidence-field">
                  <label htmlFor={`source-type-${record.id}`}>Source type</label>
                  <select
                    id={`source-type-${record.id}`}
                    value={record.source_type}
                    onChange={(event) =>
                      updateRecord(record.id, 'source_type', event.target.value)
                    }
                  >
                    {sourceTypes.map((source) => (
                      <option key={source.value} value={source.value}>
                        {source.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="evidence-field">
                  <label htmlFor={`checked-${record.id}`}>Date checked</label>
                  <input
                    id={`checked-${record.id}`}
                    type="date"
                    value={record.checked_at}
                    onChange={(event) =>
                      updateRecord(record.id, 'checked_at', event.target.value)
                    }
                  />
                </div>

                <div className="evidence-field full-width">
                  <label htmlFor={`url-${record.id}`}>Source URL (optional)</label>
                  <input
                    id={`url-${record.id}`}
                    type="url"
                    value={record.source_url}
                    onChange={(event) =>
                      updateRecord(record.id, 'source_url', event.target.value)
                    }
                    placeholder="https://example.com/company"
                  />
                </div>
              </div>
            </div>
          ))}

          <div className="evidence-form-actions">
            <button
              type="button"
              className="evidence-button secondary"
              onClick={addRecord}
            >
              + Add another claim
            </button>

            <button
              type="submit"
              className="evidence-button"
              disabled={loading}
            >
              {loading ? 'Analyzing evidence...' : 'Analyze evidence →'}
            </button>
          </div>
        </form>

        <p className="evidence-note">
          You can submit up to 1,000 evidence records per analysis.
          Source assessments are rule-based and do not independently verify
          whether a claim is true.
        </p>
      </section>

      <section className="evidence-stats-grid">
        <article className="evidence-stat-card">
          <span>Total claim groups</span>
          <strong>{result.total_claim_groups ?? 0}</strong>
          <small>Company and field combinations</small>
        </article>
        <article className="evidence-stat-card">
          <span>Conflicts</span>
          <strong>{result.conflict_count ?? 0}</strong>
          <small>Different comparable values</small>
        </article>
        <article className="evidence-stat-card">
          <span>Consistent</span>
          <strong>{result.consistent_count ?? 0}</strong>
          <small>Agreement across sources</small>
        </article>
        <article className="evidence-stat-card">
          <span>Requires review</span>
          <strong>{result.requires_review_count ?? 0}</strong>
          <small>Ambiguous or unnormalized values</small>
        </article>
      </section>

      <section className="evidence-panel">
        <div className="evidence-toolbar">
          <div>
            <h2>Evidence analysis results</h2>
            <p className="evidence-panel-description">
              Review each claim group, source assessment and evidence-strength score.
            </p>
          </div>
        </div>

        {results.length === 0 ? (
          <div className="evidence-empty">
            No analysis results yet. Add company claims above and run evidence analysis.
          </div>
        ) : (
          <div className="evidence-results-grid">
            {results.map((item, index) => {
              const key = `${item.company}::${item.field}`
              const strength = item.evidence_strength || {}

              return (
                <article className="evidence-result-card" key={`${key}-${index}`}>
                  <div className="evidence-result-top">
                    <div>
                      <h3>{item.company}</h3>
                      <p>{item.field}</p>
                    </div>
                    <span className={`evidence-status ${item.status}`}>
                      {item.status.replaceAll('_', ' ')}
                    </span>
                  </div>

                  <p>
                    {item.source_count} independent source(s) ·{' '}
                    {item.duplicate_source_count} repeated source record(s)
                  </p>

                  <div className="evidence-claim-list">
                    {(item.claims || []).map((claim, claimIndex) => (
                      <div className="evidence-claim" key={claimIndex}>
                        <strong>{claim.value}</strong>
                        <span>
                          Source: {claim.source} · Type: {claim.source_reliability?.level || 'unknown'}
                        </span>
                        <span>
                          Reliability: {claim.source_reliability?.score ?? 'N/A'}/100 ·{' '}
                          Freshness: {claim.freshness?.status || 'unknown'}
                        </span>
                        <span>
                          Checked: {formatDate(claim.checked_at)} ·{' '}
                          {claim.source_identity || 'Source identity unavailable'}
                          {claim.is_duplicate_source ? ' · Repeated source' : ''}
                        </span>
                        {claim.source_url && (
                          <span>
                            <a href={claim.source_url} target="_blank" rel="noreferrer">
                              Open source
                            </a>
                          </span>
                        )}
                        {claim.source_reliability?.reason && (
                          <span>{claim.source_reliability.reason}</span>
                        )}
                        {claim.freshness?.reason && (
                          <span>{claim.freshness.reason}</span>
                        )}
                      </div>
                    ))}
                  </div>

                  <div className="evidence-strength">
                    <div className="evidence-strength-label">
                      <span>
                        Evidence strength: {strength.label || 'unavailable'}
                      </span>
                      <strong>{strength.score ?? 0}/100</strong>
                    </div>
                    <div className="evidence-strength-track">
                      <div
                        className="evidence-strength-fill"
                        style={{ width: `${Math.max(0, Math.min(100, strength.score || 0))}%` }}
                      />
                    </div>
                    <p>{strength.explanation}</p>
                  </div>

                  {item.status === 'conflict' && (
                    <div className="evidence-resolution-form">
                      <h3>Resolve this conflict</h3>
                      <div className="evidence-field">
                        <label htmlFor={`selected-${index}`}>Select the accepted value</label>
                        <select
                          id={`selected-${index}`}
                          value={selectedValues[key] ?? item.claims?.[0]?.value ?? ''}
                          onChange={(event) =>
                            setSelectedValues((current) => ({
                              ...current,
                              [key]: event.target.value,
                            }))
                          }
                        >
                          {(item.claims || []).map((claim, claimIndex) => (
                            <option key={claimIndex} value={claim.value}>
                              {claim.value} — {claim.source}
                            </option>
                          ))}
                        </select>
                      </div>

                      <div className="evidence-field" style={{ marginTop: 12 }}>
                        <label htmlFor={`reason-${index}`}>Resolution reason (optional)</label>
                        <textarea
                          id={`reason-${index}`}
                          value={resolutionReasons[key] || ''}
                          onChange={(event) =>
                            setResolutionReasons((current) => ({
                              ...current,
                              [key]: event.target.value,
                            }))
                          }
                          placeholder="Explain why this value was selected..."
                          maxLength={1000}
                        />
                      </div>

                      <div className="evidence-field" style={{ marginTop: 12 }}>
                        <label htmlFor={`reviewer-${index}`}>Reviewer</label>
                        <input
                          id={`reviewer-${index}`}
                          value={reviewer}
                          onChange={(event) => setReviewer(event.target.value)}
                          maxLength={200}
                        />
                      </div>

                      <button
                        type="button"
                        className="evidence-button"
                        style={{ marginTop: 14 }}
                        disabled={resolvingKey === key}
                        onClick={() => resolveConflict(item)}
                      >
                        {resolvingKey === key ? 'Saving resolution...' : 'Save resolution'}
                      </button>
                    </div>
                  )}
                </article>
              )
            })}
          </div>
        )}
      </section>

      <section className="evidence-panel">
        <h2>Evidence overview</h2>
        <p className="evidence-panel-description">
          Breakdown of the current analysis by evidence status.
        </p>
        <div className="evidence-results-grid">
          {[
            { title: 'Consistent claims', items: consistent },
            { title: 'Insufficient evidence', items: insufficient },
            { title: 'Requires review', items: requiresReview },
          ].map((group) => (
            <div className="evidence-result-card" key={group.title}>
              <h3>{group.title}</h3>
              <p>{group.items.length} claim group(s)</p>
              {group.items.length === 0 ? (
                <div className="evidence-empty">No records in this category.</div>
              ) : (
                group.items.map((item, index) => (
                  <div className="evidence-claim" key={`${item.company}-${item.field}-${index}`}>
                    <strong>{item.company} — {item.field}</strong>
                    <span>
                      {(item.claims || []).map((claim) => claim.value).join(' · ')}
                    </span>
                  </div>
                ))
              )}
            </div>
          ))}
        </div>
      </section>

      <section className="evidence-panel">
        <div className="evidence-toolbar">
          <div>
            <h2>Saved evidence records</h2>
            <p className="evidence-panel-description">
              Evidence stored in the backend database.
            </p>
          </div>
          <div className="evidence-export-actions">
            <button
              type="button"
              className="evidence-button secondary"
              onClick={() => exportReport('json')}
            >
              Export JSON ↓
            </button>
            <button
              type="button"
              className="evidence-button secondary"
              onClick={() => exportReport('csv')}
            >
              Export CSV ↓
            </button>
          </div>
        </div>

        <div className="evidence-toolbar">
          <input
            aria-label="Filter exports by company"
            value={companyFilter}
            onChange={(event) => setCompanyFilter(event.target.value)}
            placeholder="Company filter for exports..."
          />
          <button
            type="button"
            className="evidence-button secondary"
            onClick={loadSavedData}
            disabled={historyLoading}
          >
            {historyLoading ? 'Refreshing...' : 'Refresh saved data'}
          </button>
        </div>

        {savedEvidence.length === 0 ? (
          <div className="evidence-empty">
            No saved evidence records found. Submit claims above to create your evidence history.
          </div>
        ) : (
          <div className="evidence-table-wrap">
            <table className="evidence-table">
              <thead>
                <tr>
                  <th>Company</th>
                  <th>Field</th>
                  <th>Value</th>
                  <th>Source</th>
                  <th>Checked</th>
                  <th>Recorded</th>
                </tr>
              </thead>
              <tbody>
                {savedEvidence
                  .filter((item) =>
                    !companyFilter.trim() ||
                    item.company?.toLowerCase().includes(companyFilter.trim().toLowerCase())
                  )
                  .map((item, index) => (
                    <tr key={item.id || index}>
                      <td>{item.company}</td>
                      <td>{item.field}</td>
                      <td>{item.value}</td>
                      <td>{item.source}</td>
                      <td>{formatDate(item.checked_at)}</td>
                      <td>{formatDate(item.recorded_at)}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="evidence-panel">
        <h2>Conflict resolution history</h2>
        <p className="evidence-panel-description">
          Human review decisions previously saved in the backend.
        </p>

        {history.length === 0 ? (
          <div className="evidence-empty">
            No conflict resolutions have been recorded yet.
          </div>
        ) : (
          <div className="evidence-table-wrap">
            <table className="evidence-table">
              <thead>
                <tr>
                  <th>Company</th>
                  <th>Field</th>
                  <th>Selected value</th>
                  <th>Reviewer</th>
                  <th>Reason</th>
                  <th>Resolved at</th>
                </tr>
              </thead>
              <tbody>
                {history.map((item) => (
                  <tr key={item.id}>
                    <td>{item.company}</td>
                    <td>{item.field}</td>
                    <td>{item.selected_value}</td>
                    <td>{item.reviewer}</td>
                    <td>{item.reason || '—'}</td>
                    <td>{formatDate(item.resolved_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <p className="evidence-note">
        Evidence strength and source reliability are transparent rule-based
        heuristics, not proof of factual accuracy. Human review is recommended
        before making business decisions.
      </p>
    </main>
  )
}

export default EvidenceDashboard
