import LeadProgress from '../components/LeadProgress'
import { useMemo, useRef, useState } from 'react'
import {
  ArrowRight, Check, CircleAlert, CircleCheck, Columns3, Database, Download, Eye,
  FileSpreadsheet, FileType, FolderOpen, Gauge, ShieldCheck, SearchCheck,
  Target, Upload, X,
} from 'lucide-react'
import './LeadIntelligenceDashboard.css'

import { API_BASE } from '../config/api'

const requiredScoringColumns = [
  'company',
  'industry',
  'location',
  'employees',
  'revenue',
  'email',
]

function LeadIntelligenceDashboard() {
  const fileInputRef = useRef(null)
  const [file, setFile] = useState(null)
  const [dragging, setDragging] = useState(false)
  const [preview, setPreview] = useState(null)
  const [quality, setQuality] = useState(null)
  const [scoring, setScoring] = useState(null)
  const [privacy, setPrivacy] = useState(null)
  const [activeTab, setActiveTab] = useState('preview')
  const [search, setSearch] = useState('')
  const [priorityFilter, setPriorityFilter] = useState('all')
  const [loading, setLoading] = useState('')
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const columns = preview?.columns || []

  const missingScoringColumns = requiredScoringColumns.filter(
    (column) => !columns.some(
      (item) => item.trim().toLowerCase() === column
    )
  )

  const filteredLeads = useMemo(() => {
    const leads = scoring?.report?.leads || []
    const query = search.trim().toLowerCase()

    return [...leads]
      .filter((lead) => {
        const matchesSearch =
          !query ||
          String(lead.company || '').toLowerCase().includes(query) ||
          String(lead.category || '').toLowerCase().includes(query)

        const matchesPriority =
          priorityFilter === 'all' ||
          String(lead.category || '').toLowerCase() === priorityFilter

        return matchesSearch && matchesPriority
      })
      .sort((a, b) => Number(b.score || 0) - Number(a.score || 0))
  }, [scoring, search, priorityFilter])

  const exportScoredLeads = () => {
    const leads = filteredLeads

    if (!leads.length) {
      setError('There are no scored leads to export.')
      return
    }

    const breakdownKeys = [
      ...new Set(leads.flatMap((lead) =>
        Object.keys(lead.score_breakdown || {})
      )),
    ]

    const headers = ['company', 'score', 'category', ...breakdownKeys]

    const escapeCsvCell = (value) => {
      let text = String(value ?? '')

      // Prevent spreadsheet formula injection.
      if (/^[\s]*[=+\-@]/.test(text)) {
        text = "'" + text
      }

      return '"' + text.replace(/"/g, '""') + '"'
    }

    const csvRows = [
      headers.map(escapeCsvCell).join(','),
      ...leads.map((lead) => {
        const breakdown = lead.score_breakdown || {}

        return headers.map((header) => {
          if (header === 'company') return escapeCsvCell(lead.company)
          if (header === 'score') return escapeCsvCell(lead.score)
          if (header === 'category') return escapeCsvCell(lead.category)
          return escapeCsvCell(breakdown[header])
        }).join(',')
      }),
    ]

    const blob = new Blob(
      ['\uFEFF' + csvRows.join('\r\n')],
      { type: 'text/csv;charset=utf-8;' }
    )

    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = 'trustlead-scored-leads.csv'
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)

    setSuccess(`${leads.length} scored leads exported successfully.`)
    setError('')
  }

  const chooseFile = (selectedFile) => {
    if (!selectedFile) return

    const extension = selectedFile.name.split('.').pop()?.toLowerCase()

    if (!['csv', 'xlsx'].includes(extension)) {
      setError('Please upload a CSV or XLSX file.')
      return
    }

    if (selectedFile.size > 10 * 1024 * 1024) {
      setError('File size must not exceed 10 MB.')
      return
    }

    setFile(selectedFile)
    setPreview(null)
    setQuality(null)
    setScoring(null)
    setPrivacy(null)
    setSearch('')
    setError('')
    setSuccess('')
    setActiveTab('preview')
  }

  const uploadDataset = async () => {
    if (!file) {
      setError('Please select a dataset first.')
      return
    }

    setLoading('upload')
    setError('')
    setSuccess('')

    try {
      const formData = new FormData()
      formData.append('file', file)

      const response = await fetch(`${API_BASE}/api/upload`, {
        method: 'POST',
        body: formData,
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Dataset upload failed.')
      }

      setPreview(data)
      if (data.dataset_id) {
        window.localStorage.setItem('trustlead_active_dataset_id', data.dataset_id)
      }
      setActiveTab('preview')
      setSuccess(
        data.dataset_id
          ? `Dataset uploaded and saved. Shared dataset ID: ${data.dataset_id}`
          : 'Dataset uploaded successfully. Preview is ready.'
      )
    } catch (err) {
      setError(err.message || 'Unable to connect to the backend.')
    } finally {
      setLoading('')
    }
  }

  const runAnalysis = async (type) => {
    if (!file) {
      setError('Upload a dataset before running an analysis.')
      return
    }

    if (type === 'scoring' && missingScoringColumns.length > 0) {
      setError(
        `Lead scoring requires these columns: ${missingScoringColumns.join(', ')}`
      )
      return
    }

    const endpoints = {
      quality: '/api/analyze',
      scoring: '/api/scoring/analyze',
      privacy: '/api/privacy/analyze',
    }

    setLoading(type)
    setError('')
    setSuccess('')

    try {
      const formData = new FormData()
      formData.append('file', file)

      const response = await fetch(`${API_BASE}${endpoints[type]}`, {
        method: 'POST',
        body: formData,
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Analysis could not be completed.')
      }

      if (type === 'quality') setQuality(data)
      if (type === 'scoring') setScoring(data)
      if (type === 'privacy') setPrivacy(data)

      setActiveTab(type)
      setSuccess(data.message || 'Analysis completed successfully.')
    } catch (err) {
      setError(err.message || 'Unable to connect to the backend.')
    } finally {
      setLoading('')
    }
  }

  const report = quality?.report
  const scoreReport = scoring?.report
  const privacyReport = privacy?.report

  const tabs = [
    { id: 'preview', label: 'Dataset preview' },
    { id: 'quality', label: 'Data quality', ready: !!quality },
    { id: 'scoring', label: 'Lead scoring', ready: !!scoring },
    { id: 'privacy', label: 'Privacy analysis', ready: !!privacy },
  ]

  const formatNumber = (value) =>
    Number(value || 0).toLocaleString()

  return (
    <main className="dashboard-content lead-dashboard">
      <header className="page-header lead-page-header">
        <div>
          <p className="eyebrow">INTELLIGENCE / LEAD MANAGEMENT</p>
          <h1>Lead Intelligence</h1>
          <p className="page-description">
            Transform raw business datasets into actionable,
            quality-checked and prioritized lead intelligence.
          </p>
        </div>
        <LeadProgress
          hasFile={!!file}
          uploaded={!!preview}
          analyzed={!!(quality || scoring || privacy)}
        />
      </header>

      {error && (
        <div className="lead-alert lead-alert-error" role="alert">
          <CircleAlert size={18} aria-hidden="true" />
          <p>{error}</p>
          <button type="button" onClick={() => setError('')} aria-label="Dismiss error"><X size={16} aria-hidden="true" /></button>
        </div>
      )}

      {success && (
        <div className="lead-alert lead-alert-success" role="status">
          <CircleCheck size={18} aria-hidden="true" />
          <p>{success}</p>
          <button type="button" onClick={() => setSuccess('')} aria-label="Dismiss message"><X size={16} aria-hidden="true" /></button>
        </div>
      )}

      <section className="lead-upload-section">
        <div className="lead-section-title">
          <div>
            <p className="eyebrow">DATA WORKSPACE</p>
            <h2>Import your lead dataset</h2>
            <p>Upload a CSV or Excel file to begin your analysis.</p>
          </div>
          {preview && (
            <span className="lead-file-ready">Dataset loaded</span>
          )}
        </div>

        <div
          className={`lead-dropzone ${dragging ? 'is-dragging' : ''} ${file ? 'has-file' : ''}`}
          onDragOver={(event) => {
            event.preventDefault()
            setDragging(true)
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(event) => {
            event.preventDefault()
            setDragging(false)
            chooseFile(event.dataTransfer.files?.[0])
          }}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,.xlsx"
            hidden
            onChange={(event) => chooseFile(event.target.files?.[0])}
          />

          <div className="lead-upload-icon" aria-hidden="true">
            {file ? <FileSpreadsheet size={26} /> : <Upload size={26} />}
          </div>

          <div className="lead-upload-copy">
            <h3>{file ? file.name : 'Drop your dataset here'}</h3>
            <p>
              {file
                ? `${(file.size / 1024).toFixed(1)} KB · Ready to upload`
                : 'Drag and drop your CSV or XLSX file, or browse your computer'}
            </p>
            <span>Maximum file size: 10 MB</span>
          </div>

          <button
            type="button"
            className="lead-secondary-button"
            onClick={() => fileInputRef.current?.click()}
          >
            <FolderOpen size={16} aria-hidden="true" />
            Browse files
          </button>
        </div>

        <div className="lead-upload-footer">
          <span>Supported formats: CSV, XLSX</span>
          <button
            type="button"
            className="lead-primary-button"
            onClick={uploadDataset}
            disabled={!file || !!loading}
          >
            {loading === 'upload' ? 'Uploading...' : 'Upload dataset'}
            <ArrowRight size={16} aria-hidden="true" />
          </button>
        </div>
      </section>

      {preview && (
        <>
          <section className="lead-stats-grid">
            <article className="lead-stat-card">
              <span className="lead-stat-icon blue" aria-hidden="true"><Database size={19} /></span>
              <p>Total records</p>
              <strong>{formatNumber(preview.total_records)}</strong>
              <span className="lead-stat-note">Uploaded dataset</span>
            </article>
            <article className="lead-stat-card">
              <span className="lead-stat-icon violet" aria-hidden="true"><Columns3 size={19} /></span>
              <p>Total columns</p>
              <strong>{formatNumber(preview.total_columns)}</strong>
              <span className="lead-stat-note">Detected fields</span>
            </article>
            <article className="lead-stat-card">
              <span className="lead-stat-icon green" aria-hidden="true"><Eye size={19} /></span>
              <p>Preview records</p>
              <strong>{formatNumber(preview.preview_rows)}</strong>
              <span className="lead-stat-note">Rows returned by API</span>
            </article>
            <article className="lead-stat-card">
              <span className="lead-stat-icon amber" aria-hidden="true"><FileType size={19} /></span>
              <p>File format</p>
              <strong>{preview.file_type}</strong>
              <span className="lead-stat-note">{preview.filename}</span>
            </article>
          </section>

          <section className="lead-analysis-section">
            <div className="lead-section-title">
              <div>
                <p className="eyebrow">ANALYSIS CENTER</p>
                <h2>Analyze your dataset</h2>
                <p>Run individual intelligence checks against your uploaded data.</p>
              </div>
            </div>

            <div className="lead-analysis-actions">
              <button
                type="button"
                className={`lead-analysis-card ${loading === 'quality' ? 'is-loading' : ''}`}
                onClick={() => runAnalysis('quality')}
                disabled={!!loading}
              >
                <span className="lead-action-icon blue" aria-hidden="true"><SearchCheck size={22} /></span>
                <span className="lead-action-content">
                  <span className="lead-action-category">Quality</span>
                  <strong>Data quality</strong>
                  <small>Missing values, duplicates and email validation</small>
                  <b>{loading === 'quality' ? 'Analyzing...' : quality ? 'Run again' : 'Analyze dataset'}<ArrowRight size={15} aria-hidden="true" /></b>
                </span>
                {quality && <span className="lead-complete-mark" role="img" aria-label="Completed"><Check size={14} /></span>}
              </button>

              <button
                type="button"
                className={`lead-analysis-card ${loading === 'scoring' ? 'is-loading' : ''}`}
                onClick={() => runAnalysis('scoring')}
                disabled={!!loading || missingScoringColumns.length > 0}
                title={missingScoringColumns.length ? `Missing columns: ${missingScoringColumns.join(', ')}` : ''}
              >
                <span className="lead-action-icon violet" aria-hidden="true"><Target size={22} /></span>
                <span className="lead-action-content">
                  <span className="lead-action-category">Prioritization</span>
                  <strong>Lead scoring</strong>
                  <small>Prioritize prospects using your existing scoring rules</small>
                  <b>{loading === 'scoring' ? 'Scoring...' : scoring ? 'Run again' : 'Score leads'}<ArrowRight size={15} aria-hidden="true" /></b>
                </span>
                {scoring && <span className="lead-complete-mark" role="img" aria-label="Completed"><Check size={14} /></span>}
              </button>

              <button
                type="button"
                className={`lead-analysis-card ${loading === 'privacy' ? 'is-loading' : ''}`}
                onClick={() => runAnalysis('privacy')}
                disabled={!!loading}
              >
                <span className="lead-action-icon green" aria-hidden="true"><ShieldCheck size={22} /></span>
                <span className="lead-action-content">
                  <span className="lead-action-category">Privacy</span>
                  <strong>Privacy analysis</strong>
                  <small>Detect potential email and phone information</small>
                  <b>{loading === 'privacy' ? 'Scanning...' : privacy ? 'Run again' : 'Scan dataset'}<ArrowRight size={15} aria-hidden="true" /></b>
                </span>
                {privacy && <span className="lead-complete-mark" role="img" aria-label="Completed"><Check size={14} /></span>}
              </button>
            </div>

            {missingScoringColumns.length > 0 && (
              <p className="lead-validation-note">
                Lead scoring is unavailable because these required columns
                are missing: {missingScoringColumns.join(', ')}.
              </p>
            )}
          </section>

          <section className="lead-results-section">
            <div className="lead-results-heading">
              <div>
                <p className="eyebrow">DATA INSIGHTS</p>
                <h2>Analysis results</h2>
              </div>
              <span className="lead-result-filename">{preview.filename}</span>
            </div>

            <div className="lead-tabs" role="tablist">
              {tabs.map((tab) => (
                <button
                  type="button"
                  key={tab.id}
                  role="tab"
                  aria-selected={activeTab === tab.id}
                  className={activeTab === tab.id ? 'active' : ''}
                  onClick={() => setActiveTab(tab.id)}
                >
                  {tab.label}
                  {tab.ready && <Check className="lead-tab-check" size={14} aria-label="ready" />}
                </button>
              ))}
            </div>

            {activeTab === 'preview' && (
              <div className="lead-table-container">
                <div className="lead-table-heading">
                  <div>
                    <h3>Dataset preview</h3>
                    <p>Showing the first {preview.preview_rows} records returned by the backend.</p>
                  </div>
                  <span>{preview.total_records} total records</span>
                </div>
                {preview.preview.length === 0 ? (
                  <div className="lead-empty-analysis"><p>No records to preview.</p></div>
                ) : (
                  <div className="lead-table-scroll">
                    <table className="lead-data-table">
                      <thead>
                        <tr>
                          {columns.map((column) => <th key={column}>{column}</th>)}
                        </tr>
                      </thead>
                      <tbody>
                        {preview.preview.map((row, index) => (
                          <tr key={index}>
                            {columns.map((column) => (
                              <td key={column}>
                                {row[column] === null || row[column] === ''
                                  ? <span className="lead-empty-cell">—</span>
                                  : String(row[column])}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}

            {activeTab === 'quality' && (
              report ? (
                <div className="lead-report-content">
                  <div className="lead-report-grid">
                    <ReportMetric label="Completeness" value={`${report.completeness_percentage}%`} />
                    <ReportMetric label="Missing values" value={formatNumber(report.missing_values)} />
                    <ReportMetric label="Duplicate companies" value={formatNumber(report.duplicate_company_records)} />
                    <ReportMetric label="Invalid emails" value={formatNumber(report.invalid_emails)} />
                  </div>
                  <div className="lead-report-panel">
                    <h3>Missing values by column</h3>
                    {Object.entries(report.missing_by_column || {}).map(([column, count]) => (
                      <div className="lead-quality-row" key={column}>
                        <span>{column}</span>
                        <div className="lead-quality-track">
                          <span style={{
                            width: `${report.total_records ? (count / report.total_records) * 100 : 0}%`
                          }} />
                        </div>
                        <strong>{count}</strong>
                      </div>
                    ))}
                    <p className="lead-report-footnote">
                      {report.valid_email_records} valid email records detected.
                      {report.email_column_found ? '' : ' No recognized email column was found.'}
                    </p>
                  </div>
                </div>
              ) : <EmptyAnalysis message="Run data quality analysis to see missing values, duplicates and email validation." />
            )}

            {activeTab === 'scoring' && (
              scoreReport ? (
                <div className="lead-report-content">
                  <div className="lead-report-grid">
                    <ReportMetric label="Total leads" value={formatNumber(scoreReport.total_leads)} />
                    <ReportMetric label="High priority" value={formatNumber(scoreReport.high_priority)} tone="green" />
                    <ReportMetric label="Medium priority" value={formatNumber(scoreReport.medium_priority)} tone="amber" />
                    <ReportMetric label="Low priority" value={formatNumber(scoreReport.low_priority)} tone="red" />
                  </div>
                  <div className="lead-report-panel">
                    <h3>Lead priority distribution</h3>
                    {[
                      { label: 'High priority', count: scoreReport.high_priority, tone: 'high' },
                      { label: 'Medium priority', count: scoreReport.medium_priority, tone: 'medium' },
                      { label: 'Low priority', count: scoreReport.low_priority, tone: 'low' },
                    ].map((item) => (
                      <div className="lead-quality-row" key={item.label}>
                        <span>{item.label}</span>
                        <div className={`lead-quality-track ${item.tone}`}>
                          <span style={{
                            width: `${scoreReport.total_leads ? (item.count / scoreReport.total_leads) * 100 : 0}%`
                          }} />
                        </div>
                        <strong>{item.count}</strong>
                      </div>
                    ))}
                  </div>
                  <div className="lead-table-container">
                    <div className="lead-table-heading">
                      <div>
                        <h3>Scored leads</h3>
                        <p>Scores are calculated using the backend's existing rule-based model.</p>
                      </div>
                      <div className="lead-results-controls">
                        <input
                          className="lead-search"
                          value={search}
                          onChange={(event) => setSearch(event.target.value)}
                          placeholder="Search company or priority..."
                          aria-label="Search company or priority"
                        />
                        <select
                          className="lead-filter"
                          value={priorityFilter}
                          onChange={(event) => setPriorityFilter(event.target.value)}
                          aria-label="Filter leads by priority"
                        >
                          <option value="all">All priorities</option>
                          <option value="high">High priority</option>
                          <option value="medium">Medium priority</option>
                          <option value="low">Low priority</option>
                        </select>
                        <button
                          type="button"
                          className="lead-secondary-button"
                          onClick={exportScoredLeads}
                          disabled={!filteredLeads.length}
                        >
                          <Download size={16} aria-hidden="true" />
                          Export CSV
                        </button>
                      </div>
                    </div>
                    <div className="lead-results-count" aria-live="polite">
                      Showing {filteredLeads.length} of {(scoring?.report?.leads || []).length} scored leads
                    </div>
                    {filteredLeads.length > 0 ? (
                      <div className="lead-table-scroll">
                        <table className="lead-data-table">
                          <thead>
                            <tr>
                              <th>Company</th>
                              <th>Score</th>
                              <th>Priority</th>
                              <th>Score breakdown</th>
                            </tr>
                          </thead>
                          <tbody>
                            {filteredLeads.map((lead, index) => {
                              const score = Math.max(0, Math.min(100, Number(lead.score) || 0))
                              const factors = Object.entries(lead.score_breakdown || {})

                              return (
                                <tr key={`${lead.company}-${index}`}>
                                  <td><strong>{lead.company || 'Unnamed company'}</strong></td>
                                  <td>
                                    <div className="lead-score-display">
                                      <strong>{score}/100</strong>
                                      <div
                                        className="lead-score-track"
                                        role="progressbar"
                                        aria-label={`${lead.company || 'Lead'} score`}
                                        aria-valuemin="0"
                                        aria-valuemax="100"
                                        aria-valuenow={score}
                                      >
                                        <span style={{ width: `${score}%` }} />
                                      </div>
                                    </div>
                                  </td>
                                  <td>
                                    <span className={`lead-priority-badge ${String(lead.category || '').toLowerCase()}`}>
                                      {lead.category || 'Uncategorized'}
                                    </span>
                                  </td>
                                  <td>
                                    {factors.length ? (
                                      <ul className="lead-score-factors">
                                        {factors.map(([key, value]) => (
                                          <li key={key}>
                                            <span>{key.replaceAll('_', ' ')}</span>
                                            <strong>{String(value)}</strong>
                                          </li>
                                        ))}
                                      </ul>
                                    ) : (
                                      <span className="lead-empty-cell">No breakdown provided</span>
                                    )}
                                  </td>
                                </tr>
                              )
                            })}
                          </tbody>
                        </table>
                      </div>
                    ) : (
                      <div className="lead-filter-empty" role="status">
                        <SearchCheck size={24} aria-hidden="true" />
                        <strong>
                          {(scoring?.report?.leads || []).length === 0
                            ? 'No scored leads returned'
                            : 'No matching leads found'}
                        </strong>
                        <p>
                          {(scoring?.report?.leads || []).length === 0
                            ? 'The scoring analysis returned no lead records.'
                            : 'Try changing your search or selecting a different priority filter.'}
                        </p>
                        {(search || priorityFilter !== 'all') && (
                          <button
                            type="button"
                            className="lead-secondary-button"
                            onClick={() => {
                              setSearch('')
                              setPriorityFilter('all')
                            }}
                          >
                            Clear filters
                          </button>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              ) : <EmptyAnalysis message="Run lead scoring to see priority categories and individual lead scores." />
            )}

            {activeTab === 'privacy' && (
              privacyReport ? (
                <div className="lead-report-content">
                  <div className="lead-report-grid">
                    <ReportMetric label="Potential emails" value={formatNumber(privacyReport.potential_emails_detected)} />
                    <ReportMetric label="Potential phones" value={formatNumber(privacyReport.potential_phones_detected)} />
                    <ReportMetric label="Email columns" value={privacyReport.email_columns_detected?.length || 0} />
                    <ReportMetric label="Phone columns" value={privacyReport.phone_columns_detected?.length || 0} />
                  </div>
                  <div className="lead-report-panel">
                    <h3>Detected data fields</h3>
                    <p>Email columns: {(privacyReport.email_columns_detected || []).join(', ') || 'None detected'}</p>
                    <p>Phone columns: {(privacyReport.phone_columns_detected || []).join(', ') || 'None detected'}</p>
                    <p className="lead-report-footnote">
                      Potential personal data is detected using pattern-based checks.
                      Review the results before making data-handling decisions.
                    </p>
                  </div>
                  <div className="lead-table-container">
                    <div className="lead-table-heading">
                      <div>
                        <h3>Masked dataset</h3>
                        <p>Personal information detected by the backend is masked where recognized.</p>
                      </div>
                      <span>{privacyReport.total_records} records</span>
                    </div>
                    <MaskedDataTable rows={privacyReport.masked_data || []} />
                  </div>
                </div>
              ) : <EmptyAnalysis message="Run privacy analysis to detect and view masked email and phone information." />
            )}
          </section>
        </>
      )}

      {!preview && (
        <section className="lead-empty-workspace">
          <div className="lead-empty-illustration" aria-hidden="true"><Database size={30} /></div>
          <h2>Your intelligence workspace is ready</h2>
          <p>Upload a dataset to preview your records, evaluate data quality, score leads and inspect potential personal information.</p>
        </section>
      )}
    </main>
  )
}

function ReportMetric({ label, value, tone = '' }) {
  return (
    <article className="lead-report-metric">
      <span>{label}</span>
      <strong className={tone}>{value}</strong>
    </article>
  )
}

function EmptyAnalysis({ message }) {
  return (
    <div className="lead-empty-analysis">
      <Gauge size={30} aria-hidden="true" />
      <h3>No analysis available yet</h3>
      <p>{message}</p>
    </div>
  )
}

function MaskedDataTable({ rows }) {
  if (!rows.length) {
    return <div className="lead-empty-analysis"><p>No masked records were returned.</p></div>
  }

  const columns = Object.keys(rows[0])

  return (
    <div className="lead-table-scroll">
      <table className="lead-data-table">
        <thead>
          <tr>{columns.map((column) => <th key={column}>{column}</th>)}</tr>
        </thead>
        <tbody>
          {rows.slice(0, 10).map((row, index) => (
            <tr key={index}>
              {columns.map((column) => (
                <td key={column}>{String(row[column] ?? '')}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default LeadIntelligenceDashboard


