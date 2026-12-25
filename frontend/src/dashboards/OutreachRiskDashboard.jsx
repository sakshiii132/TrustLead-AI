import { useEffect, useState } from 'react'
import {
  Ban, CircleAlert, CircleCheck, Database, Inbox, LoaderCircle, Plus,
  RefreshCw, ShieldBan, ShieldCheck, TriangleAlert, Users,
} from 'lucide-react'
import './OutreachRiskDashboard.css'

import { API_BASE } from '../config/api'

function findColumn(record, possibleNames) {
  const key = Object.keys(record || {}).find((column) =>
    possibleNames.includes(column.toLowerCase().replace(/[\s_-]/g, ''))
  )

  return key ? record[key] : ''
}

function OutreachRiskDashboard() {
  const [sharedDataset, setSharedDataset] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [screening, setScreening] = useState(false)
  const [screeningResults, setScreeningResults] = useState([])
  const [screeningError, setScreeningError] = useState('')

  const [suppressionForm, setSuppressionForm] = useState({
    entity_type: 'email',
    identifier: '',
    reason: '',
    added_by: 'Workspace Admin',
  })
  const [addingSuppression, setAddingSuppression] = useState(false)
  const [suppressionMessage, setSuppressionMessage] = useState('')
  const [suppressionError, setSuppressionError] = useState('')

  // Suppression records management
  const [suppressionRecords, setSuppressionRecords] = useState([])
  const [recordsLoading, setRecordsLoading] = useState(false)
  const [recordsError, setRecordsError] = useState('')
  const [recordSearch, setRecordSearch] = useState('')
  const [entityFilter, setEntityFilter] = useState('all')
  const [statusFilter, setStatusFilter] = useState('all')
  const [deactivatingId, setDeactivatingId] = useState(null)

  const loadSuppressionRecords = async () => {
    setRecordsLoading(true)
    setRecordsError('')

    try {
      const response = await fetch(
        `${API_BASE}/api/suppression/records?organization_id=default`
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          data.detail || 'Unable to load suppression records.'
        )
      }

      setSuppressionRecords(data.records || [])
    } catch (err) {
      setRecordsError(
        err.message || 'Could not connect to the backend.'
      )
    } finally {
      setRecordsLoading(false)
    }
  }

  const handleSuppressionChange = (event) => {
    const { name, value } = event.target
    setSuppressionForm((current) => ({
      ...current,
      [name]: value,
    }))
  }

  const addSuppressionRecord = async (event) => {
    event.preventDefault()
    setAddingSuppression(true)
    setSuppressionMessage('')
    setSuppressionError('')

    try {
      const response = await fetch(
        `${API_BASE}/api/suppression/add`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            ...suppressionForm,
            organization_id: 'default',
          }),
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          data.detail || 'Unable to add the suppression record.'
        )
      }

      setSuppressionMessage(data.message || 'Suppression record created successfully.')
      setSuppressionForm((current) => ({
        ...current,
        identifier: '',
        reason: '',
      }))
      setScreeningResults([])
      await loadSuppressionRecords()
    } catch (err) {
      setSuppressionError(
        err.message || 'Could not connect to the backend.'
      )
    } finally {
      setAddingSuppression(false)
    }
  }

  const deactivateSuppressionRecord = async (recordId) => {
    const confirmed = window.confirm(
      'Deactivate this suppression record? The record will remain in history.'
    )

    if (!confirmed) return

    setDeactivatingId(recordId)
    setRecordsError('')

    try {
      const response = await fetch(
        `${API_BASE}/api/suppression/records/${recordId}/deactivate?organization_id=default`,
        { method: 'PATCH' }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          data.detail || 'Unable to deactivate suppression record.'
        )
      }

      await loadSuppressionRecords()
      setScreeningResults([])
    } catch (err) {
      setRecordsError(
        err.message || 'Could not connect to the backend.'
      )
    } finally {
      setDeactivatingId(null)
    }
  }

  const loadSharedDataset = async () => {
    const datasetId = window.localStorage.getItem(
      'trustlead_active_dataset_id'
    )

    if (!datasetId) {
      setSharedDataset(null)
      setError('No shared dataset found. Upload a dataset in Lead Intelligence first.')
      return
    }

    setLoading(true)
    setError('')

    try {
      const response = await fetch(
        `${API_BASE}/api/datasets/${encodeURIComponent(datasetId)}`
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          data.detail || 'Unable to load the shared dataset.'
        )
      }

      setSharedDataset(data)
    } catch (err) {
      setError(err.message || 'Could not connect to the backend.')
      setSharedDataset(null)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    Promise.resolve().then(() => {
      loadSharedDataset()
      loadSuppressionRecords()
    })
  }, [])

  const records = sharedDataset?.records || []
  const dataset = sharedDataset?.dataset

  const filteredSuppressionRecords = suppressionRecords.filter((record) => {
    const search = recordSearch.trim().toLowerCase()

    const matchesSearch =
      !search ||
      [record.identifier, record.reason, record.added_by]
        .some((value) => String(value || '').toLowerCase().includes(search))

    const matchesEntity =
      entityFilter === 'all' || record.entity_type === entityFilter

    const matchesStatus =
      statusFilter === 'all' ||
      (statusFilter === 'active' && record.active === 1) ||
      (statusFilter === 'inactive' && record.active === 0)

    return matchesSearch && matchesEntity && matchesStatus
  })

  const runBulkScreening = async () => {
    if (records.length === 0) {
      setScreeningError('No dataset records are available to screen.')
      return
    }

    setScreening(true)
    setScreeningError('')
    setScreeningResults([])

    try {
      const results = await Promise.all(
        records.map(async (record, index) => {
          const company = String(
            findColumn(record, [
              'company',
              'companyname',
              'organization',
              'organizationname',
            ]) || ''
          ).trim()

          const email = String(
            findColumn(record, [
              'email',
              'emailaddress',
              'workemail',
            ]) || ''
          ).trim()

          const checks = []

          for (const item of [
            { entity_type: 'company', identifier: company },
            { entity_type: 'email', identifier: email },
          ]) {
            if (!item.identifier) continue

            const response = await fetch(
              `${API_BASE}/api/suppression/check`,
              {
                method: 'POST',
                headers: {
                  'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                  ...item,
                  organization_id: 'default',
                }),
              }
            )

            const data = await response.json()

            if (!response.ok) {
              throw new Error(
                data.detail || `Suppression check failed for ${item.entity_type}.`
              )
            }

            checks.push({
              entity_type: item.entity_type,
              identifier: item.identifier,
              is_suppressed: data.is_suppressed,
              reason: data.reason || '',
            })
          }

          return {
            row: record.row_number || index + 1,
            company: company || 'Not provided',
            email: email || 'Not provided',
            checks,
            is_blocked: checks.some((check) => check.is_suppressed),
          }
        })
      )

      setScreeningResults(results)
    } catch (err) {
      setScreeningError(
        err.message || 'Unable to complete bulk suppression screening.'
      )
    } finally {
      setScreening(false)
    }
  }

  const activeCount = suppressionRecords.filter((record) => record.active === 1).length
  const recordsAvailable = !recordsLoading && !(recordsError && suppressionRecords.length === 0)
  const hasResults = screeningResults.length > 0
  const blockedCount = screeningResults.filter((item) => item.is_blocked).length
  const clearCount = screeningResults.length - blockedCount
  const uncheckedCount = screeningResults.filter((item) => item.checks.length === 0).length

  const metrics = [
    { label: 'Active suppressions', value: recordsAvailable ? activeCount : null, note: 'Records currently marked active', icon: ShieldBan, tone: 'cyan' },
    { label: 'Contacts in dataset', value: dataset?.total_records ?? null, note: 'From the shared dataset', icon: Users, tone: 'blue' },
    { label: 'Blocked contacts', value: hasResults ? blockedCount : null, note: hasResults ? 'Do not contact' : 'Run bulk screening', icon: Ban, tone: 'bad' },
    { label: 'Clear contacts', value: hasResults ? clearCount : null, note: hasResults ? 'No suppression match' : 'Run bulk screening', icon: CircleCheck, tone: 'ok' },
  ]

  const renderCheck = (check) => {
    if (!check) return <span className="outreach-muted">Not checked</span>
    if (!check.is_suppressed) return <span className="outreach-check-clear">Clear</span>
    return <span className="outreach-check-blocked">Suppressed: {check.reason || 'Restricted'}</span>
  }

  return (
    <main className="dashboard-content outreach-dashboard">
      <header className="outreach-heading">
        <div>
          <p className="eyebrow">INTELLIGENCE / OUTREACH COMPLIANCE</p>
          <h1>Outreach Risk</h1>
          <p className="page-description">
            Protect your outreach workflows with suppression intelligence and contact screening.
          </p>
        </div>

        <div className="outreach-heading-actions">
          <span className={`outreach-connection ${dataset ? 'connected' : ''}`} role="status">
            <Database size={15} aria-hidden="true" />
            {loading ? 'Checking dataset...' : dataset ? 'Shared dataset connected' : 'No shared dataset'}
          </span>
          <button
            type="button"
            className="outreach-refresh-button"
            onClick={loadSharedDataset}
            disabled={loading}
          >
            <RefreshCw size={15} aria-hidden="true" />
            {loading ? 'Loading...' : 'Refresh dataset'}
          </button>
          <a className="outreach-screen-button" href="#suppression-identifier">
            <Plus size={16} aria-hidden="true" />
            Add suppression
          </a>
        </div>
      </header>

      <section className="outreach-metrics" aria-label="Outreach risk overview">
        {metrics.map(({ label, value, note, icon: Icon, tone }) => (
          <article className="outreach-metric" key={label}>
            <i className={`outreach-metric-icon ${tone}`} aria-hidden="true"><Icon size={19} /></i>
            <span>{label}</span>
            <strong className={value === null ? 'unavailable' : ''}>{value === null ? 'Not available' : value}</strong>
            <small>{note}</small>
          </article>
        ))}
      </section>

      <section className="outreach-section">
        <div className="outreach-section-heading">
          <div>
            <h2>Bulk contact screening</h2>
            <p>Uses the dataset already uploaded through Lead Intelligence.</p>
          </div>
          <span className="outreach-status">Shared dataset</span>
        </div>

        {loading && (
          <p className="outreach-message" role="status">
            <LoaderCircle className="outreach-spin" size={17} aria-hidden="true" />
            Loading your shared dataset...
          </p>
        )}

        {error && (
          <div className="outreach-message outreach-error" role="alert">
            <CircleAlert size={17} aria-hidden="true" />
            {error}
          </div>
        )}

        {dataset && (
          <>
            <div className="outreach-dataset-summary">
              <div><span>Dataset</span><strong>{dataset.filename}</strong></div>
              <div><span>Total records</span><strong>{dataset.total_records}</strong></div>
              <div><span>Total columns</span><strong>{dataset.total_columns}</strong></div>
            </div>

            <div className="outreach-screening-actions">
              <div>
                <h3>Suppression screening</h3>
                <p>
                  Checks each company and email against your suppression list.
                  Phone numbers are not checked by bulk screening.
                </p>
              </div>
              <button
                type="button"
                className="outreach-screen-button"
                onClick={runBulkScreening}
                disabled={screening || loading || records.length === 0}
              >
                {screening
                  ? <LoaderCircle className="outreach-spin" size={16} aria-hidden="true" />
                  : <ShieldCheck size={16} aria-hidden="true" />}
                {screening ? 'Screening records...' : 'Run bulk screening'}
              </button>
            </div>

            {screeningError && (
              <div className="outreach-message outreach-error" role="alert">
                <CircleAlert size={17} aria-hidden="true" />
                {screeningError}
              </div>
            )}

            {hasResults && (
              <div className="outreach-screening-results">
                <h3>Screening results</h3>

                <div className="outreach-result-summary">
                  <div><span>Records screened</span><strong>{screeningResults.length}</strong></div>
                  <div className="blocked"><span>Blocked records</span><strong>{blockedCount}</strong></div>
                  <div className="clear"><span>Clear records</span><strong>{clearCount}</strong></div>
                </div>

                {blockedCount > 0 && (
                  <div className="outreach-message outreach-error" role="alert">
                    <Ban size={17} aria-hidden="true" />
                    Do not contact blocked records ({blockedCount}). They match your suppression list.
                  </div>
                )}

                {uncheckedCount > 0 && (
                  <div className="outreach-message outreach-warning" role="alert">
                    <TriangleAlert size={17} aria-hidden="true" />
                    Review before outreach: {uncheckedCount} record(s) have no company or email, so nothing
                    was checked. They are still counted as clear.
                  </div>
                )}

                <div className="outreach-table-wrapper">
                  <table className="outreach-table">
                    <thead>
                      <tr>
                        <th>Company</th><th>Email</th><th>Company check</th><th>Email check</th><th>Outreach status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {screeningResults.map((item) => {
                        const companyCheck = item.checks.find((check) => check.entity_type === 'company')
                        const emailCheck = item.checks.find((check) => check.entity_type === 'email')

                        return (
                          <tr key={item.row} className={item.is_blocked ? 'is-blocked' : ''}>
                            <td>{item.company}</td>
                            <td>{item.email}</td>
                            <td>{renderCheck(companyCheck)}</td>
                            <td>{renderCheck(emailCheck)}</td>
                            <td>
                              <span className={item.is_blocked ? 'outreach-risk-badge blocked' : 'outreach-risk-badge clear'}>
                                {item.is_blocked
                                  ? <Ban size={12} aria-hidden="true" />
                                  : <CircleCheck size={12} aria-hidden="true" />}
                                {item.is_blocked ? 'BLOCKED' : 'CLEAR'}
                              </span>
                            </td>
                          </tr>
                        )
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            <h3 className="outreach-subheading">Dataset contacts</h3>
            <div className="outreach-table-wrapper">
              <table className="outreach-table">
                <thead>
                  <tr>
                    <th>Company</th>
                    <th>Email</th>
                    <th>Industry</th>
                    <th>Location</th>
                    <th>Employees</th>
                  </tr>
                </thead>

                <tbody>
                  {records.map((record, index) => (
                    <tr key={record.row_number || index}>
                      <td>
                        {findColumn(record, [
                          'company',
                          'companyname',
                          'organization',
                          'organizationname',
                        ]) || 'Not provided'}
                      </td>
                      <td>
                        {findColumn(record, [
                          'email',
                          'emailaddress',
                          'workemail',
                        ]) || 'Not provided'}
                      </td>
                      <td>
                        {findColumn(record, ['industry']) || '—'}
                      </td>
                      <td>
                        {findColumn(record, [
                          'location',
                          'headquarters',
                          'city',
                        ]) || '—'}
                      </td>
                      <td>
                        {findColumn(record, [
                          'employees',
                          'employeecount',
                          'staff',
                        ]) || '—'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {records.length === 0 && (
              <p className="outreach-message">The shared dataset contains no records.</p>
            )}
          </>
        )}
      </section>

      <section className="outreach-suppression-manager">
        <div className="outreach-suppression-heading">
          <div>
            <h2>Add to suppression list</h2>
            <p>Restrict companies or contacts from future sales outreach.</p>
          </div>
          <span className="outreach-status">Administrator</span>
        </div>

              <form
                className="outreach-suppression-form"
                onSubmit={addSuppressionRecord}
              >
                <div className="outreach-form-field">
                  <label htmlFor="suppression-entity-type">Entity type</label>
                  <select
                    id="suppression-entity-type"
                    name="entity_type"
                    value={suppressionForm.entity_type}
                    onChange={handleSuppressionChange}
                  >
                    <option value="company">Company</option>
                    <option value="email">Email</option>
                    <option value="phone">Phone</option>
                  </select>
                </div>

                <div className="outreach-form-field">
                  <label htmlFor="suppression-identifier">Identifier</label>
                  <input
                    id="suppression-identifier"
                    name="identifier"
                    type="text"
                    value={suppressionForm.identifier}
                    onChange={handleSuppressionChange}
                    placeholder="Enter company, email, or phone"
                    maxLength={500}
                    required
                  />
                </div>

                <div className="outreach-form-field">
                  <label htmlFor="suppression-reason">Reason for suppression</label>
                  <input
                    id="suppression-reason"
                    name="reason"
                    type="text"
                    value={suppressionForm.reason}
                    onChange={handleSuppressionChange}
                    placeholder="Explain why outreach is restricted"
                    maxLength={1000}
                    required
                  />
                </div>

                <div className="outreach-form-field">
                  <label htmlFor="suppression-added-by">Added by</label>
                  <input
                    id="suppression-added-by"
                    name="added_by"
                    type="text"
                    value={suppressionForm.added_by}
                    onChange={handleSuppressionChange}
                    maxLength={200}
                    required
                  />
                </div>

                <button
                  type="submit"
                  className="outreach-screen-button"
                  disabled={addingSuppression}
                >
                  {addingSuppression
                    ? <LoaderCircle className="outreach-spin" size={16} aria-hidden="true" />
                    : <Plus size={16} aria-hidden="true" />}
                  {addingSuppression
                    ? 'Adding record...'
                    : 'Add to suppression list'}
                </button>
              </form>

        {suppressionMessage && (
          <div className="outreach-message outreach-success" role="status">
            <CircleCheck size={17} aria-hidden="true" />
            {suppressionMessage}
          </div>
        )}

        {suppressionError && (
          <div className="outreach-message outreach-error" role="alert">
            <CircleAlert size={17} aria-hidden="true" />
            {suppressionError}
          </div>
        )}
      </section>

      <section className="outreach-records-manager">
        <div className="outreach-records-heading">
          <div>
            <h2>Suppression records</h2>
            <p>Review and manage your organization's restricted contacts and companies.</p>
          </div>
          <span className="outreach-record-count">{suppressionRecords.length} total records</span>
        </div>

              <div className="outreach-record-filters">
                <input
                  type="search"
                  value={recordSearch}
                  onChange={(event) => setRecordSearch(event.target.value)}
                  placeholder="Search identifier, reason, or administrator..."
                  aria-label="Search suppression records"
                />

                <select
                  value={entityFilter}
                  onChange={(event) => setEntityFilter(event.target.value)}
                  aria-label="Filter by entity type"
                >
                  <option value="all">All entity types</option>
                  <option value="company">Company</option>
                  <option value="email">Email</option>
                  <option value="phone">Phone</option>
                </select>

                <select
                  value={statusFilter}
                  onChange={(event) => setStatusFilter(event.target.value)}
                  aria-label="Filter by record status"
                >
                  <option value="all">All statuses</option>
                  <option value="active">Active</option>
                  <option value="inactive">Inactive</option>
                </select>

                <button
                  type="button"
                  className="outreach-refresh-button"
                  onClick={loadSuppressionRecords}
                  disabled={recordsLoading}
                >
                  <RefreshCw size={15} aria-hidden="true" />
                  {recordsLoading ? 'Refreshing...' : 'Refresh'}
                </button>
              </div>

        {recordsError && (
          <div className="outreach-message outreach-error" role="alert">
            <CircleAlert size={17} aria-hidden="true" />
            {recordsError}
          </div>
        )}

        {recordsLoading ? (
          <p className="outreach-message" role="status">
            <LoaderCircle className="outreach-spin" size={17} aria-hidden="true" />
            Loading suppression records...
          </p>
        ) : filteredSuppressionRecords.length === 0 ? (
          <p className="outreach-message">
            <Inbox size={17} aria-hidden="true" />
            {!recordsAvailable
              ? 'Suppression records are unavailable. Check the backend, then refresh.'
              : suppressionRecords.length === 0
                ? 'No suppression records yet.'
                : 'No suppression records match your search or filters.'}
          </p>
        ) : (
                <div className="outreach-records-table-wrap">
                  <table className="outreach-records-table">
                    <thead>
                      <tr>
                        <th>Identifier</th>
                        <th>Type</th>
                        <th>Reason</th>
                        <th>Added by</th>
                        <th>Created</th>
                        <th>Status</th>
                        <th>Action</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredSuppressionRecords.map((record) => (
                        <tr key={record.id}>
                          <td>{record.identifier}</td>
                          <td>{record.entity_type}</td>
                          <td>{record.reason}</td>
                          <td>{record.added_by}</td>
                          <td>
                            {record.created_at
                              ? new Date(
                                  `${record.created_at.replace(' ', 'T')}Z`
                                ).toLocaleString()
                              : '—'}
                          </td>
                          <td>
                            <span
                              className={
                                record.active === 1
                                  ? 'outreach-record-active'
                                  : 'outreach-record-inactive'
                              }
                            >
                              {record.active === 1 ? 'Active' : 'Inactive'}
                            </span>
                          </td>
                          <td>
                            {record.active === 1 ? (
                              <button
                                type="button"
                                className="outreach-deactivate-button"
                                onClick={() =>
                                  deactivateSuppressionRecord(record.id)
                                }
                                disabled={deactivatingId === record.id}
                              >
                                {deactivatingId === record.id
                                  ? 'Deactivating...'
                                  : 'Deactivate'}
                              </button>
                            ) : (
                              <span className="outreach-muted">—</span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
        )}
      </section>
    </main>
  )
}

export default OutreachRiskDashboard
