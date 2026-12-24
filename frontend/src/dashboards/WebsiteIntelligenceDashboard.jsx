import { useState } from 'react'
import { API_BASE } from '../config/api'
import './WebsiteIntelligenceDashboard.css'

function ResultList({ title, items, emptyText }) {
  return (
    <section className="website-result-card">
      <h3>{title}</h3>
      {items.length > 0 ? (
        <ul>
          {items.map((item, index) => (
            <li key={`${item}-${index}`}>{item}</li>
          ))}
        </ul>
      ) : (
        <p className="website-empty-value">{emptyText}</p>
      )}
    </section>
  )
}

function WebsiteIntelligenceDashboard() {
  const [url, setUrl] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const intelligence = result?.intelligence

  const scanWebsite = async (event) => {
    event.preventDefault()
    setError('')
    setResult(null)

    const submittedUrl = url.trim()

    if (!submittedUrl) {
      setError('Enter a company website URL to begin.')
      return
    }

    setLoading(true)

    try {
      const response = await fetch(
        `${API_BASE}/api/website-intelligence/scan`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({ url: submittedUrl }),
        }
      )

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          typeof data.detail === 'string'
            ? data.detail
            : 'The website scan could not be completed.'
        )
      }

      setResult(data)
    } catch (err) {
      setError(
        err.message || 'Unable to connect to the Website Intelligence API.'
      )
    } finally {
      setLoading(false)
    }
  }

  const socialProfiles = intelligence?.social_profiles || []
  const emailSources = intelligence?.email_sources || []
  const crawlSummary = result?.crawl_summary || {}
  const scannedPages = result?.pages || []
  const failedPages = crawlSummary.failed_pages || []


  return (
    <main className="website-intelligence-dashboard">
      <header className="website-page-header">
        <div>
          <span className="website-eyebrow">COMPANY RESEARCH</span>
          <h1>Website Intelligence</h1>
          <p>
            Extract public company information from a website and turn it into
            structured research data.
          </p>
        </div>
        <span className="website-header-tag">
          <span className="website-status-dot" />
          Website scanner
        </span>
      </header>

      <section className="website-scan-panel">
        <div className="website-section-heading">
          <div>
            <span className="website-step-label">WEBSITE DISCOVERY</span>
            <h2>Scan a company website</h2>
            <p>
              Enter a publicly accessible website URL to extract its available
              company information.
            </p>
          </div>
          <div className="website-scan-symbol" aria-hidden="true">↗</div>
        </div>

        <form onSubmit={scanWebsite} className="website-scan-form">
          <label htmlFor="company-website-url">Company website URL</label>
          <div className="website-input-row">
            <input
              id="company-website-url"
              type="url"
              value={url}
              onChange={(event) => setUrl(event.target.value)}
              placeholder="https://www.example.com"
              maxLength={2048}
              required
              disabled={loading}
            />
            <button type="submit" disabled={loading}>
              {loading ? 'Scanning website...' : 'Scan website'}
              {!loading && <span aria-hidden="true"> →</span>}
            </button>
          </div>
          <p className="website-input-hint">
            Only public HTTP and HTTPS websites are supported. Unsafe or private
            network destinations are rejected by the backend.
          </p>
        </form>

        {error && (
          <div className="website-error" role="alert">
            <strong>Scan unsuccessful</strong>
            <span>{error}</span>
          </div>
        )}

        {loading && (
          <div className="website-loading" role="status">
            <span className="website-spinner" />
            <span>Retrieving and analyzing public website content...</span>
          </div>
        )}
      </section>

      {!result && !loading && (
        <section className="website-empty-state">
          <div className="website-empty-icon" aria-hidden="true">⌕</div>
          <h2>Ready to research a company?</h2>
          <p>
            Scan a website to discover its page information, contact details,
            social profiles and publicly visible company messaging.
          </p>
          <div className="website-feature-list">
            <span>Page metadata</span>
            <span>Contact discovery</span>
            <span>Social profiles</span>
            <span>Website content</span>
          </div>
        </section>
      )}

      {result && intelligence && (
        <section className="website-results">
          <div className="website-results-heading">
            <div>
              <span className="website-step-label">SCAN RESULTS</span>
              <h2>
                {intelligence.company_name_candidate || 'Website overview'}
              </h2>
              <p>Public website information extracted successfully.</p>
            </div>
            <span className="website-unverified-badge">
              Unverified data
            </span>
          </div>

          <div className="website-verification-notice">
            <strong>Research disclaimer</strong>
            <p>
              {result.verification_note ||
                'Extracted website information has not been independently verified.'}
              {' '}Do not treat these details as confirmed evidence until
              independently reviewed.
            </p>
          </div>

          <div className="website-overview-grid">
            <article className="website-result-card website-wide-card">
              <span className="website-card-label">PAGE TITLE</span>
              <h3>{intelligence.page_title || 'Not available'}</h3>
              <p>
                {intelligence.meta_description ||
                  'No meta description was found on this page.'}
              </p>
            </article>

            <article className="website-result-card">
              <span className="website-card-label">HTTP STATUS</span>
              <div className="website-large-value">
                {result.http_status ?? '—'}
              </div>
              <p>Website response status</p>
            </article>

            <article className="website-result-card">
              <span className="website-card-label">VERIFICATION</span>
              <div className="website-large-value website-warning-text">
                Unverified
              </div>
              <p>Independent verification pending</p>
            </article>
          </div>

          <div className="website-results-grid">
            <ResultList
              title="Detected headings"
              items={intelligence.headings || []}
              emptyText="No headings detected."
            />
            <ResultList
              title="Email addresses"
              items={intelligence.emails || []}
              emptyText="No email addresses detected."
            />
            <section className="website-result-card website-email-sources">
              <div className="website-email-heading">
                <div>
                  <h3>Email source attribution</h3>
                  <p>
                    Public pages where these email addresses were discovered.
                  </p>
                </div>
                <span className="website-email-count">
                  {emailSources.length} addresses
                </span>
              </div>

              {emailSources.length > 0 ? (
                <ul className="website-email-source-list">
                  {emailSources.map((item, index) => (
                    <li key={`${item.email}-${index}`}>
                      <div className="website-email-address">
                        {item.email}
                        <span>Unverified</span>
                      </div>

                      <div className="website-email-origin">
                        {(item.source_urls || []).map((sourceUrl, sourceIndex) => (
                          <a
                            key={`${sourceUrl}-${sourceIndex}`}
                            href={sourceUrl}
                            target="_blank"
                            rel="noopener noreferrer"
                          >
                            {item.page_titles?.[sourceIndex] || sourceUrl}
                          </a>
                        ))}
                      </div>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="website-empty-value">
                  No email source attribution is available for this scan.
                </p>
              )}

              <p className="website-email-disclaimer">
                Addresses are extracted from publicly accessible website
                content. Their validity and ownership have not been verified.
              </p>
            </section>
            <ResultList
              title="Phone numbers"
              items={intelligence.phone_numbers || []}
              emptyText="No phone numbers detected."
            />

            <section className="website-result-card">
              <h3>Social profiles</h3>
              {socialProfiles.length > 0 ? (
                <ul>
                  {socialProfiles.map((profile, index) => (
                    <li key={`${profile.url}-${index}`}>
                      <span>{profile.platform}</span>
                      <a
                        href={profile.url}
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        Open profile ↗
                      </a>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="website-empty-value">
                  No social profiles detected.
                </p>
              )}
            </section>
          </div>

          <section className="website-crawl-section">
            <div className="website-crawl-heading">
              <div>
                <span className="website-step-label">CRAWL REPORT</span>
                <h2>Website pages discovered</h2>
                <p>
                  The scanner checks relevant same-origin pages subject to
                  website access rules and crawl limits.
                </p>
              </div>
              <span className="website-crawl-limit">
                Maximum {crawlSummary.maximum_pages ?? 8} pages
              </span>
            </div>

            <div className="website-crawl-stats">
              <article className="website-crawl-stat">
                <span>Pages scanned</span>
                <strong>{crawlSummary.pages_scanned ?? scannedPages.length}</strong>
              </article>
              <article className="website-crawl-stat">
                <span>Pages failed</span>
                <strong>{crawlSummary.pages_failed ?? 0}</strong>
              </article>
              <article className="website-crawl-stat">
                <span>Pages skipped</span>
                <strong>{crawlSummary.pages_skipped ?? 0}</strong>
              </article>
            </div>

            <section className="website-result-card website-crawl-list">
              <h3>Successfully scanned pages</h3>
              {scannedPages.length > 0 ? (
                <ul>
                  {scannedPages.map((page, index) => (
                    <li key={`${page.final_url || page.requested_url}-${index}`}>
                      <div className="website-crawl-page">
                        <strong>
                          {page.intelligence?.page_title || 'Untitled page'}
                        </strong>
                        <span className="website-crawl-success">Scanned</span>
                        <a
                          href={page.final_url || page.requested_url}
                          target="_blank"
                          rel="noopener noreferrer"
                        >
                          {page.final_url || page.requested_url}
                        </a>
                        <small>
                          HTTP {page.http_status ?? 'Unavailable'} ? Unverified source
                        </small>
                      </div>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="website-empty-value">No page details were returned.</p>
              )}
            </section>

            {failedPages.length > 0 && (
              <section className="website-result-card website-crawl-list">
                <h3>Skipped or unsuccessful pages</h3>
                <ul>
                  {failedPages.map((page, index) => (
                    <li key={`${page.requested_url}-${index}`}>
                      <div className="website-crawl-page">
                        <strong>{page.requested_url}</strong>
                        <span className="website-crawl-warning">
                          {page.status || 'Unsuccessful'}
                        </span>
                        <p>{page.reason || 'No additional details available.'}</p>
                      </div>
                    </li>
                  ))}
                </ul>
              </section>
            )}
          </section>

          <section className="website-result-card website-source-card">
            <h3>Scan source and metadata</h3>
            <dl>
              <div>
                <dt>Requested URL</dt>
                <dd>{result.requested_url || '—'}</dd>
              </div>
              <div>
                <dt>Final URL</dt>
                <dd>{result.final_url || '—'}</dd>
              </div>
              <div>
                <dt>Extracted at</dt>
                <dd>{intelligence.extracted_at || result.fetched_at || '—'}</dd>
              </div>
              <div>
                <dt>Source verification status</dt>
                <dd>{intelligence.verification_status || 'unverified'}</dd>
              </div>
            </dl>
          </section>

          {intelligence.page_text_excerpt && (
            <section className="website-result-card website-excerpt-card">
              <h3>Website content excerpt</h3>
              <p>{intelligence.page_text_excerpt}</p>
            </section>
          )}

          <div className="website-results-footer">
            <span>Extraction complete</span>
            <span>No evidence records were automatically created.</span>
          </div>
        </section>
      )}
    </main>
  )
}

export default WebsiteIntelligenceDashboard