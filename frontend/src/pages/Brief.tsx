import { useEffect, useState } from 'react'
import { api } from '../api'
import {
  Panel,
  Field,
  Empty,
  Notice
} from '../components/Panel'
import {
  useWorkflow,
  Feedback,
  Heading,
  Facts,
  rows
} from '../components/Workflow'
import type { Row } from '../components/Workflow'


function BriefSections({
  content,
  readOnly,
  onChange
}: {
  content: string
  readOnly: boolean
  onChange: (value: string) => void
}) {
  const sections = content.split(/(?=^## )/m)

  return (
    <div style={{ display: 'grid', gap: '16px' }}>
      {sections.map((section, index) => {
        const newline = section.indexOf('\n')

        const originalHeading =
          newline === -1
            ? section
            : section.slice(0, newline)

        const heading = originalHeading
          .replace(/^#+\s*/, '')
          .trim()

        const body =
          newline === -1
            ? ''
            : section.slice(newline + 1)
                .replace(/^\n/, '')
                .replace(/\n\n$/, '')

        if (!heading && !body) return null

        return (
          <Panel
            key={index}
            title={heading || 'Brief content'}
          >
            {body || index > 0 ? (
              <Field label="Section content">
                <textarea
                  rows={Math.min(
                    24,
                    Math.max(
                      3,
                      body.split('\n').length + 2
                    )
                  )}
                  readOnly={readOnly}
                  value={body}
                  style={{
                    width: '100%',
                    lineHeight: '1.8',
                    resize: 'vertical'
                  }}
                  onChange={e => {
                    const updated = [...sections]

                    updated[index] =
                      originalHeading +
                      '\n\n' +
                      e.target.value +
                      '\n\n'

                    onChange(updated.join(''))
                  }}
                />
              </Field>
            ) : null}
          </Panel>
        )
      })}
    </div>
  )
}


export default function Brief({
  projectId
}: {
  projectId: string
}) {
  const w = useWorkflow(projectId, [
    '/briefs',
    '/requirements',
    '/approvals',
    '/clarifications'
  ])

  const [draft, setDraft] = useState<Row | null>(null)
  const [notes, setNotes] = useState('')

  const versions = rows(w.data[0])
  const req = rows(w.data[1])
  const approvals = rows(w.data[2])
  const clarifications = rows(w.data[3])

  const criteria = rows(draft?.acceptance_criteria)

  const unanswered = clarifications.filter(
    q => q.status !== 'Answered'
  ).length

  const accepted = criteria.filter(
    c =>
      c.review_status === 'Accepted' &&
      String(c.criterion || '').trim() &&
      req.some(
        r => r.requirement_code === c.requirement_code
      )
  ).length

  const complete =
    criteria.length > 0 &&
    accepted === criteria.length &&
    req.every(r =>
      criteria.some(
        c => c.requirement_code === r.requirement_code
      )
    )

  useEffect(() => {
    setDraft(null)
    setNotes('')
  }, [projectId])


  function update(index: number, patch: Row) {
    setDraft(current =>
      current
        ? {
            ...current,
            acceptance_criteria: rows(
              current.acceptance_criteria
            ).map((criterion, i) =>
              i === index
                ? { ...criterion, ...patch }
                : criterion
            )
          }
        : null
    )
  }


  async function save() {
    if (!draft) return

    await api.put(`/api/briefs/${draft.id}`, {
      brief_content: draft.brief_content,
      acceptance_criteria: criteria
    })
  }


  async function generateDraft() {
    const generated = await api.post<Row>(
      w.base + '/briefs/generate'
    )

    setDraft(generated)
    setNotes('')
  }


  async function openVersion(version: Row) {
    const selected = await api.get<Row>(
      `/api/briefs/${version.id}`
    )

    setDraft(selected)
    setNotes('')
  }


  return (
    <>
      <Heading
        title="Project Brief"
        subtitle="Review project scope, client decisions, deliverables and acceptance criteria before establishing the approved baseline."
      />

      <Feedback w={w} />

      {/* Brief versions */}

      <Panel
        title="Brief versions"
        action={
          <button
            className="primary"
            disabled={w.busy || !req.length}
            onClick={() =>
              w.act(generateDraft, 'Draft generated.')
            }
          >
            Generate draft
          </button>
        }
      >
        {!versions.length && (
          <Empty>No brief versions yet.</Empty>
        )}

        {versions.map(version => (
          <div
            className="wf-line"
            key={version.id}
          >
            <span>
              Version {version.version_number}
              {' · '}
              {version.status}

              {draft?.id === version.id && (
                <strong> · Currently open</strong>
              )}
            </span>

            <button
              className="secondary"
              disabled={w.busy}
              onClick={() =>
                w.act(
                  () => openVersion(version),
                  ''
                )
              }
            >
              Open
            </button>
          </div>
        ))}
      </Panel>

      {draft && (
        <>
          {/* Brief overview */}

          <Panel
            title={`Version ${draft.version_number} · ${draft.status}`}
          >
            <Facts
              items={[
                ['Requirements', req.length],
                [
                  'Client decisions',
                  clarifications.filter(
                    q => q.status === 'Answered'
                  ).length
                ],
                ['Unresolved decisions', unanswered],
                ['Acceptance criteria', criteria.length]
              ]}
            />

            <p className="muted">
              Review each section of the project brief.
              Changes can be saved while this version
              remains a draft.
            </p>

            {draft.status === 'Draft' && (
              <button
                className="secondary"
                disabled={w.busy}
                onClick={() =>
                  w.act(save, 'Brief saved successfully.')
                }
              >
                Save brief
              </button>
            )}
          </Panel>

          {/* Structured brief sections */}

          <BriefSections
            content={draft.brief_content || ''}
            readOnly={draft.status !== 'Draft'}
            onChange={value =>
              setDraft(current =>
                current
                  ? {
                      ...current,
                      brief_content: value
                    }
                  : null
              )
            }
          />

          {/* Acceptance criteria */}

          <Panel title="Acceptance Criteria">
            <Facts
              items={[
                ['Total criteria', criteria.length],
                ['Accepted', accepted],
                [
                  'Pending review',
                  criteria.length - accepted
                ],
                [
                  'Review status',
                  complete ? 'Complete' : 'Incomplete'
                ]
              ]}
            />

            <p className="muted">
              Link each criterion to a requirement,
              ensure that it is measurable and review
              it before approval.
            </p>

            {!criteria.length && (
              <Empty>
                No acceptance criteria recorded.
              </Empty>
            )}

            {criteria.map((criterion, index) => (
              <div
                className="mini-card"
                key={index}
              >
                <Field label="Linked requirement">
                  <select
                    disabled={draft.status !== 'Draft'}
                    value={
                      criterion.requirement_code || ''
                    }
                    onChange={e =>
                      update(index, {
                        requirement_code: e.target.value,
                        review_status: 'Pending Review'
                      })
                    }
                  >
                    <option value="">
                      Select requirement
                    </option>

                    {req.map(requirement => (
                      <option
                        key={requirement.id}
                        value={
                          requirement.requirement_code
                        }
                      >
                        {requirement.requirement_code}
                        {' · '}
                        {requirement.title}
                      </option>
                    ))}
                  </select>
                </Field>

                <Field
                  label={`Acceptance criterion ${index + 1}`}
                >
                  <textarea
                    rows={3}
                    readOnly={draft.status !== 'Draft'}
                    value={criterion.criterion || ''}
                    onChange={e =>
                      update(index, {
                        criterion: e.target.value,
                        review_status: 'Pending Review'
                      })
                    }
                  />
                </Field>

                <Field label="Review status">
                  <select
                    disabled={draft.status !== 'Draft'}
                    value={
                      criterion.review_status ||
                      'Pending Review'
                    }
                    onChange={e =>
                      update(index, {
                        review_status: e.target.value
                      })
                    }
                  >
                    <option>Pending Review</option>
                    <option>Accepted</option>
                    <option>Needs Revision</option>
                  </select>
                </Field>

                {draft.status === 'Draft' && (
                  <button
                    className="secondary"
                    onClick={() =>
                      setDraft(current =>
                        current
                          ? {
                              ...current,
                              acceptance_criteria:
                                rows(
                                  current.acceptance_criteria
                                ).filter(
                                  (_, i) => i !== index
                                )
                            }
                          : null
                      )
                    }
                  >
                    Remove criterion
                  </button>
                )}
              </div>
            ))}

            {draft.status === 'Draft' && (
              <button
                className="secondary"
                onClick={() =>
                  setDraft(current =>
                    current
                      ? {
                          ...current,
                          acceptance_criteria: [
                            ...rows(
                              current.acceptance_criteria
                            ),
                            {
                              criterion: '',
                              requirement_code: '',
                              review_status: 'Pending Review'
                            }
                          ]
                        }
                      : null
                  )
                }
              >
                Add criterion
              </button>
            )}
          </Panel>

          {/* Review and approval */}

          {draft.status === 'Draft' && (
            <Panel title="Review and Approval">
              <Notice>
                {unanswered} unanswered clarifications.
                Resolve or explicitly document outstanding
                decisions before approval.
              </Notice>

              {!complete && (
                <p className="muted">
                  All acceptance criteria must be linked,
                  completed and accepted before approving
                  the baseline.
                </p>
              )}

              <Field label="Reviewer notes">
                <textarea
                  rows={4}
                  value={notes}
                  placeholder="Record review observations or approval notes..."
                  onChange={e =>
                    setNotes(e.target.value)
                  }
                />
              </Field>

              <div className="actions">
                <button
                  className="secondary"
                  disabled={w.busy}
                  onClick={() =>
                    w.act(
                      save,
                      'Draft and reviews saved.'
                    )
                  }
                >
                  Save draft and reviews
                </button>

                <button
                  className="secondary"
                  disabled={w.busy}
                  onClick={() =>
                    w.act(async () => {
                      await save()

                      await api.post(
                        w.base + '/approvals',
                        {
                          brief_version_id: draft.id,
                          decision: 'revision_requested',
                          reviewer_notes: notes
                        }
                      )

                      setDraft(
                        await api.get<Row>(
                          `/api/briefs/${draft.id}`
                        )
                      )
                    }, 'Revision requested.')
                  }
                >
                  Request revision
                </button>

                <button
                  className="primary"
                  disabled={w.busy || !complete}
                  onClick={() => {
                    if (
                      confirm(
                        'Approve this version as the project baseline?'
                      )
                    ) {
                      void w.act(async () => {
                        await save()

                        await api.post(
                          w.base + '/approvals',
                          {
                            brief_version_id: draft.id,
                            decision: 'approved',
                            reviewer_notes: notes
                          }
                        )

                        setDraft(
                          await api.get<Row>(
                            `/api/briefs/${draft.id}`
                          )
                        )
                      }, 'Baseline approved.')
                    }
                  }}
                >
                  Approve baseline
                </button>
              </div>
            </Panel>
          )}
        </>
      )}

      {/* Approval history */}

      <Panel title="Approval History">
        {!approvals.length && (
          <Empty>
            No approval decisions recorded yet.
          </Empty>
        )}

        {approvals.map(approval => (
          <div
            className="wf-line"
            key={approval.id}
          >
            <span>
              {approval.decision}
              {approval.reviewer_notes
                ? ` · ${approval.reviewer_notes}`
                : ''}
            </span>

            <small>{approval.decided_at}</small>
          </div>
        ))}
      </Panel>
    </>
  )
}