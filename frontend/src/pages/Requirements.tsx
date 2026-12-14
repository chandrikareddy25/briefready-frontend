
import { useEffect, useState } from 'react'
import { api } from '../api'
import { Panel, Field, Empty } from '../components/Panel'
import {
  useWorkflow,
  Feedback,
  Heading,
  rows,
  text,
} from '../components/Workflow'
import type { Row } from '../components/Workflow'

function formatLabel(key: string) {
  return key
    .replace(/_/g, ' ')
    .replace(/\b\w/g, letter => letter.toUpperCase())
}

function formatValue(value: unknown): string {
  if (value === null || value === undefined || value === '') {
    return 'Not specified'
  }

  if (typeof value === 'object') {
    return JSON.stringify(value, null, 2)
  }

  return String(value)
}

function formatDate(value: unknown): string {
  if (!value) return 'Not recorded'

  const date = new Date(String(value))

  return Number.isNaN(date.getTime())
    ? String(value)
    : date.toLocaleString()
}

function normalizeHistory(result: any): Row[] {
  if (Array.isArray(result)) return result

  for (const key of ['history', 'records', 'items', 'data']) {
    if (Array.isArray(result?.[key])) {
      return result[key]
    }
  }

  throw new Error('Unexpected history response format.')
}

export default function Requirements({
  projectId,
}: {
  projectId: string
}) {
  const w = useWorkflow(projectId, ['/requirements'])

  const [draft, setDraft] = useState<Row | null>(null)
  const [history, setHistory] = useState<Row[]>([])
  const [historyRequirement, setHistoryRequirement] =
    useState<Row | null>(null)

  const [historyLoading, setHistoryLoading] = useState(false)
  const [historyError, setHistoryError] = useState('')
  const [search, setSearch] = useState('')

  const all = rows(w.data[0])

  useEffect(() => {
    setDraft(null)
    setHistory([])
    setHistoryRequirement(null)
    setHistoryError('')
    setSearch('')
  }, [projectId])

  const filtered = all.filter(r =>
    `${text(r.title)} ${text(r.description)} ${text(r.requirement_code)}`
      .toLowerCase()
      .includes(search.toLowerCase())
  )

  async function openHistory(requirement: Row) {
    setDraft(null)
    setHistoryRequirement(requirement)
    setHistory([])
    setHistoryError('')
    setHistoryLoading(true)

    try {
      const result = await api.get(
        `/api/requirements/${requirement.id}/history`
      )

      setHistory(normalizeHistory(result))
    } catch (error: any) {
      setHistoryError(
        error.message || 'Unable to load requirement history.'
      )
    } finally {
      setHistoryLoading(false)
    }
  }
  useEffect(() => {
    if (draft || historyRequirement) {
      document
        .getElementById('requirement-detail-panel')
        ?.scrollIntoView({
          behavior: 'smooth',
          block: 'start'
        })
    }
  }, [draft?.id, historyRequirement?.id])

  function openReview(requirement: Row) {
    setHistoryRequirement(null)
    setHistory([])
    setHistoryError('')
    setDraft({ ...requirement })
  }

  return (
    <>
      <Heading
        title="Requirements"
        subtitle="Review source-backed requirements and track their changes."
      />

      <Feedback w={w} />

      <Panel
        title={`${all.length} active requirements`}
        action={
          <input
            placeholder="Search requirements"
            value={search}
            onChange={e => setSearch(e.target.value)}
          />
        }
      >
        {!filtered.length && (
          <Empty>
            {all.length
              ? 'No matching requirements found.'
              : 'No requirements yet. Run request analysis first.'}
          </Empty>
        )}

        {filtered.map(r => (
          <details key={r.id}>
            <summary>
              {r.requirement_code} · {r.title}

              <span className="pill">
                {r.approval_status}
              </span>
            </summary>

            <p>{r.description}</p>

            <small>
              {r.requirement_type} · {r.priority}
            </small>

            <p className="muted">
              Source: {text(r.source)}
            </p>

            <div className="actions">
              <button
                className="secondary"
                disabled={historyLoading || w.busy}
                onClick={() => openReview(r)}
              >
                Review / edit
              </button>

              <button
                className="secondary"
                disabled={historyLoading || w.busy}
                onClick={() => openHistory(r)}
              >
                History
              </button>

              <button
                className="secondary"
                disabled={w.busy || historyLoading}
                onClick={() => {
                  if (confirm('Deactivate this requirement?')) {
                    void w.act(() =>
                      api.delete(`/api/requirements/${r.id}`)
                    )
                  }
                }}
              >
                Deactivate
              </button>
            </div>
          </details>
        ))}
      </Panel>
<div
  id="requirement-detail-panel"
  style={{ scrollMarginTop: '24px' }}
/>
      {draft && (
        <Panel
          title={`Review ${draft.requirement_code}`}
          action={
            <button
              className="secondary"
              onClick={() => setDraft(null)}
            >
              Close
            </button>
          }
        >
          <div className="form">
            <Field label="Title">
              <input
                value={draft.title}
                onChange={e =>
                  setDraft({
                    ...draft,
                    title: e.target.value,
                  })
                }
              />
            </Field>

            <Field label="Description">
              <textarea
                rows={4}
                value={draft.description}
                onChange={e =>
                  setDraft({
                    ...draft,
                    description: e.target.value,
                  })
                }
              />
            </Field>

            <Field label="Review status">
              <select
                value={draft.approval_status}
                onChange={e =>
                  setDraft({
                    ...draft,
                    approval_status: e.target.value,
                  })
                }
              >
                <option>Pending</option>
                <option>Approved</option>
              </select>
            </Field>

            <button
              className="primary"
              disabled={w.busy}
              onClick={() =>
                w.act(async () => {
                  await api.put(
                    `/api/requirements/${draft.id}`,
                    {
                      title: draft.title,
                      description: draft.description,
                      approval_status: draft.approval_status,
                      change_reason: 'Human review',
                    }
                  )

                  setDraft(null)
                })
              }
            >
              Save review
            </button>
          </div>
        </Panel>
      )}

      {historyRequirement && (
        <Panel
          title={`History — ${historyRequirement.requirement_code}`}
          action={
            <button
              className="secondary"
              onClick={() => {
                setHistoryRequirement(null)
                setHistory([])
              }}
            >
              Close
            </button>
          }
        >
          <h3>{historyRequirement.title}</h3>

          <p className="muted">
            Recorded changes to this requirement.
          </p>

          {historyLoading && <p>Loading history...</p>}

          {historyError && (
            <p role="alert">{historyError}</p>
          )}

          {!historyLoading &&
            !historyError &&
            history.length === 0 && (
              <Empty>
                No recorded changes for this requirement.
              </Empty>
            )}

          {!historyLoading &&
            !historyError &&
            history.map((h, index) => {
              const timestamp =
                h.changed_at ||
                h.created_at ||
                h.updated_at ||
                h.timestamp

              return (
                <article
                  className="mini-card"
                  key={h.id || index}
                >
                  <div className="row-between">
                    <strong>
                      Change record {index + 1}
                    </strong>

                    <span className="pill">
                      {h.change_type || 'History'}
                    </span>
                  </div>

                  <p className="muted">
                    {formatDate(timestamp)}
                  </p>

                  {Object.entries(h)
                    .filter(([key]) =>
                      ![
                        'id',
                        'requirement_id',
                        'project_id',
                        'changed_at',
                        'created_at',
                        'updated_at',
                        'timestamp',
                        'change_type',
                      ].includes(key)
                    )
                    .map(([key, value]) => (
                      <div key={key}>
                        <strong>
                          {formatLabel(key)}
                        </strong>

                        <p style={{
                          whiteSpace: 'pre-wrap',
                          overflowWrap: 'anywhere',
                        }}>
                          {formatValue(value)}
                        </p>
                      </div>
                    ))}
                </article>
              )
            })}
        </Panel>
      )}
    </>
  )
}
