
import { useState } from 'react'
import './App.css'

type Status = 'confirmed' | 'unclear' | 'missing'

type Requirement = {
  id: string
  text: string
  status: Status
  kind: string
  source_quote: string | null
  evidence_verified: boolean
  review_required: boolean
  user_edited?: boolean
}

type Decision = {
  id: string
  question: string
  reason: string
  status: string
}

type Dependency = {
  decision_id: string
  requirement_id: string
  reason: string
  approved: boolean
}

type Analysis = {
  original_request: string
  requirements: Requirement[]
  decisions: Decision[]
  links: Dependency[]
}

const API = (
  import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'
).replace(/\/$/, '')

const SAMPLE =
  'Build a modern event website quickly. It should have a registration form and schedule. No payment system.'

function App() {
  const [request, setRequest] = useState('')
  const [result, setResult] = useState<Analysis | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [filter, setFilter] = useState<Status | 'all'>('all')
  const [draft, setDraft] = useState<string | null>(null)
  const [stale, setStale] = useState(false)

  async function analyze() {
    setLoading(true)
    setError('')
    setResult(null)
    setDraft(null)
    setStale(false)
    setFilter('all')

    try {
      const response = await fetch(`${API}/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ request })
      })

      if (!response.ok) {
        throw new Error('Analysis failed. Check your backend.')
      }

      setResult(await response.json())
    } catch {
      setError('Unable to analyze. Make sure FastAPI is running.')
    } finally {
      setLoading(false)
    }
  }

  function updateResult(fn: (old: Analysis) => Analysis) {
    setResult(old => old ? fn(old) : old)
    if (draft !== null) setStale(true)
  }

  function editRequirement(id: string, changes: Partial<Requirement>) {
    updateResult(old => ({
      ...old,
      requirements: old.requirements.map(item =>
        item.id === id ? { ...item, ...changes } : item
      )
    }))
  }

  async function copy(text: string) {
    try {
      await navigator.clipboard.writeText(text)
      setNotice('Copied to clipboard.')
    } catch {
      setNotice('Copy failed. Select and copy the text manually.')
    }
  }

  const requirements = result?.requirements || []

  const targets = requirements.filter(
    r => r.status === 'confirmed' &&
      ['deliverable', 'feature'].includes(r.kind)
  )

  const links = (result?.links || []).filter(
    link => targets.some(r => r.id === link.requirement_id)
  )

  const impact = (id: string) =>
    new Set(
      links.filter(l => l.decision_id === id)
        .map(l => l.requirement_id)
    ).size

  const decisions = [...(result?.decisions || [])]
    .sort((a, b) => impact(b.id) - impact(a.id))

  const reviewed = requirements.filter(
    r => r.status === 'confirmed' &&
      r.evidence_verified && !r.review_required
  )

  const checklist = reviewed
    .filter(r => ['deliverable', 'feature'].includes(r.kind))
    .map(r => `- [ ] ${r.text}`)
    .join('\n') || 'No reviewed deliverables yet.'

  const questions = decisions
    .map((d, i) => `${i + 1}. ${d.question}`)
    .join('\n')

  const generatedBrief = [
    'PROJECT BRIEF',
    '',
    'REVIEWED REQUIREMENTS',
    ...reviewed.filter(r => r.kind !== 'exclusion')
      .map(r => `- ${r.text}${r.user_edited ? ' (edited wording)' : ''}`),
    '',
    'EXCLUSIONS',
    ...reviewed.filter(r => r.kind === 'exclusion')
      .map(r => `- ${r.text}`),
    '',
    'UNRESOLVED / NEEDS REVIEW',
    ...requirements.filter(r => !reviewed.includes(r))
      .map(r => `- ${r.text} (${r.status})`),
    '',
    'DELIVERABLES CHECKLIST',
    checklist,
    '',
    'CLIENT QUESTIONS',
    questions
  ].join('\n')

  return (
    <>
      <header className="navbar">
        <div className="brand">BriefReady<span>.</span></div>
        <div className="team">TEAM ACE · CodePulse</div>
      </header>

      <main className="container">
        <section className="hero">
          <p className="eyebrow">PROJECT SCOPE WORKSPACE</p>
          <h1>Clarify before you commit.</h1>
          <p>Turn a vague client request into a structured, reviewable brief.</p>
        </section>

        <section className="panel">
          <div className="section-heading">
            <h2>Client request</h2>
            <button className="secondary" disabled={loading}
              onClick={() => {
                setRequest(SAMPLE)
                setResult(null)
                setDraft(null)
              }}>
              Try example
            </button>
          </div>

          <textarea
            className="request-input"
            placeholder="Paste your client's project request here..."
            value={request}
            maxLength={12000}
            disabled={loading}
            onChange={e => {
              setRequest(e.target.value)
              setResult(null)
              setDraft(null)
            }}
          />

          <div className="toolbar">
            <small>{request.length} / 12,000 characters</small>
            <button disabled={loading || request.trim().length < 3}
              onClick={analyze}>
              {loading ? 'Analyzing...' : 'Analyze request →'}
            </button>
          </div>

          <p className="muted">Rule-based analysis · Human review required</p>
          {error && <p className="error">{error}</p>}
        </section>

        {result && (
          <>
            <div className="stats">
              {(['confirmed', 'unclear', 'missing'] as Status[]).map(status => (
                <button
                  className={`stat ${status}`}
                  key={status}
                  onClick={() => setFilter(filter === status ? 'all' : status)}
                >
                  <strong>
                    {requirements.filter(r => r.status === status).length}
                  </strong>
                  <span>{status}</span>
                </button>
              ))}
            </div>

            <section className="panel">
              <h2>Original request</h2>
              <blockquote>{result.original_request}</blockquote>
            </section>

            <div className="workspace">
              <section className="panel">
                <div className="section-heading">
                  <h2>Requirements review</h2>
                  <button className="secondary"
                    onClick={() => setFilter('all')}>
                    Show all
                  </button>
                </div>

                {requirements
                  .filter(r => filter === 'all' || r.status === filter)
                  .map(r => (
                    <article className="requirement" key={r.id}>
                      <div className="section-heading">
                        <span className={`tag ${r.status}`}>{r.status}</span>
                        <small>{r.kind.replaceAll('_', ' ')}</small>
                      </div>

                      <input
                        value={r.text}
                        onChange={e => editRequirement(r.id, {
                          text: e.target.value,
                          review_required: true,
                          user_edited: true
                        })}
                      />

                      {r.source_quote && (
                        <blockquote>{r.source_quote}</blockquote>
                      )}

                      <small>
                        {r.evidence_verified
                          ? '✓ Exact source quote found'
                          : 'No verified source quote'}
                      </small>

                      {r.user_edited && (
                        <small> · User-edited wording</small>
                      )}

                      <select value={r.status}
                        onChange={e => editRequirement(r.id, {
                          status: e.target.value as Status,
                          review_required: true
                        })}>
                        <option value="confirmed" disabled={!r.evidence_verified}>
                          Confirmed
                        </option>
                        <option value="unclear">Unclear</option>
                        <option value="missing">Missing</option>
                      </select>

                      {r.status === 'confirmed' && r.evidence_verified && (
                        <label className="check">
                          <input type="checkbox" checked={!r.review_required}
                            onChange={e => editRequirement(r.id, {
                              review_required: !e.target.checked
                            })} />
                          Reviewed interpretation
                        </label>
                      )}
                    </article>
                  ))}
              </section>

              <section className="panel">
                <h2>Decision impact</h2>
                <p className="muted">Questions ranked by potentially affected work.</p>

                {decisions.map(d => (
                  <article className="decision" key={d.id}>
                    <strong>{d.question}</strong>
                    <p className="impact">{impact(d.id)} affected work items</p>

                    {links.filter(l => l.decision_id === d.id).map(link => (
                      <div className="dependency" key={link.requirement_id}>
                        <strong>
                          {targets.find(r => r.id === link.requirement_id)?.text}
                        </strong>
                        <small>{link.reason}</small>
                        <button className="secondary"
                          onClick={() => updateResult(old => ({
                            ...old,
                            links: old.links.map(l =>
                              l.decision_id === link.decision_id &&
                              l.requirement_id === link.requirement_id
                                ? { ...l, approved: !l.approved } : l
                            )
                          }))}>
                          {link.approved ? 'Reviewed link' : 'Approve link'}
                        </button>
                        <button className="text-button"
                          onClick={() => updateResult(old => ({
                            ...old,
                            links: old.links.filter(l =>
                              !(l.decision_id === link.decision_id &&
                                l.requirement_id === link.requirement_id)
                            )
                          }))}>
                          Remove
                        </button>
                      </div>
                    ))}

                    <select value="" onChange={e => {
                      const id = e.target.value
                      if (!id) return

                      updateResult(old => ({
                        ...old,
                        links: [...old.links, {
                          decision_id: d.id,
                          requirement_id: id,
                          reason: 'User-suggested planning dependency',
                          approved: false
                        }]
                      }))
                    }}>
                      <option value="">Add affected item...</option>
                      {targets.filter(r => !links.some(l =>
                        l.decision_id === d.id &&
                        l.requirement_id === r.id
                      )).map(r => (
                        <option value={r.id} key={r.id}>{r.text}</option>
                      ))}
                    </select>
                  </article>
                ))}

                <button onClick={() => copy(questions)}>
                  Copy client questions
                </button>
              </section>
            </div>

            <section className="panel">
              <div className="section-heading">
                <h2>Project brief</h2>
                <button className="secondary" onClick={() => {
                  setDraft(null)
                  setStale(false)
                }}>
                  Regenerate
                </button>
              </div>

              {stale && (
                <p className="error">Requirements changed. Regenerate the brief before copying.</p>
              )}

              <textarea className="brief-input"
                value={draft ?? generatedBrief}
                onChange={e => setDraft(e.target.value)} />

              <div className="toolbar">
                <button className="secondary"
                  onClick={() => copy(checklist)}>
                  Copy checklist
                </button>
                <button disabled={stale}
                  onClick={() => copy(draft ?? generatedBrief)}>
                  Copy brief
                </button>
              </div>
              <p role="status">{notice}</p>
            </section>
          </>
        )}
      </main>
    </>
  )
}

export default App
