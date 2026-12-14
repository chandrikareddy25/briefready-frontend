import { useState } from 'react'
import { api } from '../api'
import { Panel, Field, Empty, Notice } from '../components/Panel'
import {
  useWorkflow,
  Feedback,
  Heading,
  Facts,
  rows,
  text
} from '../components/Workflow'

export default function RequestAnalysis({
  projectId
}: {
  projectId: string
}) {
  const w = useWorkflow(projectId, [
    '',
    '/requirements',
    '/clarifications',
    '/files',
    '/analysis/latest'
  ])

  const [edit, setEdit] = useState<string | null>(null)
  const [file, setFile] = useState<File | null>(null)
  const [mode, setMode] = useState('append')

  const project = w.data[0]
  const requirements = rows(w.data[1])
  const questions = rows(w.data[2])
  const savedAnalysis = w.data[4]

  const result =
    savedAnalysis && Object.keys(savedAnalysis).length > 0
      ? savedAnalysis
      : null

  const findings = rows(
    result?.ambiguities ?? result?.findings
  )

  const isMissingDecision = (category: unknown) => {
    const value = String(category ?? '').toLowerCase()

    return (
      value.includes('missing') ||
      value.includes('unspecified')
    )
  }

  const ambiguities = findings.filter(
    r => !isMissingDecision(r.category || r.finding_type)
  )

  const missingDecisions = findings.filter(
    r => isMissingDecision(r.category || r.finding_type)
  )

  const criteria = rows(result?.acceptance_criteria)
  const evidenceGuidance = rows(result?.evidence_guidance)

  return (
    <>
      <Heading
        title="Request analysis"
        subtitle="Understand the original request before defining the scope."
      />

      <Feedback w={w} />

      <Panel title="Original client request">
        <Field label="Request text">
          <textarea
            rows={6}
            value={edit ?? project?.original_request ?? ''}
            onChange={e => setEdit(e.target.value)}
          />
        </Field>

        <div className="actions">
          <button
            className="secondary"
            disabled={w.busy || edit === null}
            onClick={() =>
              w.act(async () => {
                await api.put(w.base, {
                  original_request: edit
                })
                setEdit(null)
              })
            }
          >
            Save request
          </button>

          <button
            className="primary"
            disabled={
              w.busy ||
              edit !== null ||
              !projectId ||
              !project ||
              requirements.length > 0 ||
              !!result
            }
            onClick={() =>
              w.act(async () => {
                await api.post(w.base + '/analyze')
              }, 'Analysis finished. Review the results.')
            }
          >
            {w.busy ? 'Please wait…' : 'Run analysis'}
          </button>
        </div>

        {(requirements.length > 0 || result) && (
          <Notice>
            This project already has analysis results.
            Create a new project for fresh analysis to
            preserve review history.
          </Notice>
        )}

        <p className="muted">
          AI analysis may take several minutes.
          Results require human review.
        </p>

        <details>
          <summary>Import PDF or DOCX (10 MB max)</summary>

          <div className="form">
            <input
              type="file"
              accept=".pdf,.docx"
              onChange={e =>
                setFile(e.target.files?.[0] ?? null)
              }
            />

            <select
              value={mode}
              onChange={e => setMode(e.target.value)}
            >
              <option value="append">
                Append to request
              </option>
              <option value="replace">
                Replace request
              </option>
            </select>

            <button
              className="secondary"
              disabled={!file || w.busy}
              onClick={() =>
                w.act(async () => {
                  if (!file) return

                  const f = new FormData()

                  f.append('file', file)
                  f.append('request_action', mode)

                  await api.upload(
                    w.base + '/request-document',
                    f
                  )

                  setEdit(null)
                  setFile(null)
                })
              }
            >
              Import document
            </button>

            {rows(w.data[3]).map((f, i) => (
              <small key={i}>
                {text(
                  f.original_filename ||
                  f.filename ||
                  f.file_name
                )}
              </small>
            ))}
          </div>
        </details>
      </Panel>

      <Facts
        items={[
          ['Saved requirements', requirements.length],
          ['Ambiguities', ambiguities.length],
          ['Missing decisions', missingDecisions.length],
          ['Clarifications', questions.length]
        ]}
      />

      {result && (
        <Notice>
          Saved AI-assisted analysis.
          Review all results against the original request.
        </Notice>
      )}

      {result?.request_changed && (
        <Notice>
          The original request has changed since analysis.
          These results reflect the previously analyzed request.
        </Notice>
      )}

      <Panel title="Extracted requirements">
        {requirements.length ? (
          requirements.map(r => (
            <details key={r.id}>
              <summary>
                {r.requirement_code} · {r.title}{' '}
                <span className="pill">
                  {r.priority}
                </span>
              </summary>

              <p>{r.description}</p>

              <small>
                Source evidence:{' '}
                {text(r.source_quote || r.source) ||
                  'Not supplied'}
              </small>
            </details>
          ))
        ) : (
          <Empty>No saved requirements yet.</Empty>
        )}
      </Panel>

      <Panel title="Ambiguities">
        <p className="muted">
          Unclear statements and findings that require
          further interpretation or clarification.
        </p>

        {!result ? (
          <Empty>No saved analysis yet.</Empty>
        ) : ambiguities.length ? (
          ambiguities.map((r, i) => (
            <details key={r.id || i}>
              <summary>
                {text(r.name || r.title)}{' '}
                <span className="pill">
                  {text(r.severity)}
                </span>
              </summary>

              <p>{text(r.description)}</p>

              {r.category && (
                <p>
                  <strong>Category: </strong>
                  {text(r.category)}
                </p>
              )}

              {r.impact && (
                <p>
                  <strong>Impact: </strong>
                  {text(r.impact)}
                </p>
              )}

              {r.recommended_action && (
                <p>
                  <strong>Recommended action: </strong>
                  {text(r.recommended_action)}
                </p>
              )}
            </details>
          ))
        ) : (
          <Empty>No ambiguities identified in the saved analysis.</Empty>
        )}
      </Panel>

      <Panel title="Missing decisions">
        <p className="muted">
          Information not specified or decisions not yet
          confirmed in the original client request.
        </p>

        {!result ? (
          <Empty>No saved analysis yet.</Empty>
        ) : missingDecisions.length ? (
          missingDecisions.map((r, i) => (
            <details key={r.id || i}>
              <summary>
                {text(r.name || r.title)}{' '}
                <span className="pill">
                  {text(r.severity)}
                </span>
              </summary>

              <p>{text(r.description)}</p>

              {r.impact && (
                <p>
                  <strong>Impact: </strong>
                  {text(r.impact)}
                </p>
              )}

              {r.recommended_action && (
                <p>
                  <strong>Decision required: </strong>
                  {text(r.recommended_action)}
                </p>
              )}

              {Array.isArray(r.clarification_questions) &&
                r.clarification_questions.map(
                  (q: unknown, index: number) => (
                    <p key={index}>
                      <strong>Clarification: </strong>
                      {text(q)}
                    </p>
                  )
                )}
            </details>
          ))
        ) : (
          <Empty>No missing decisions identified in the saved analysis.</Empty>
        )}
      </Panel>

      <Panel title="Clarification questions">
        <p className="muted">
          Enter client responses in Clarification Studio.
        </p>

        {questions.length ? (
          questions.map(q => (
            <div className="wf-line" key={q.id}>
              <span>{q.question}</span>
              <span className="pill">{q.status}</span>
            </div>
          ))
        ) : (
          <Empty>No clarification questions yet.</Empty>
        )}
      </Panel>

      <Panel title="Draft acceptance criteria">
        <p className="muted">
          Original AI suggestions. Edit and approve the
          actual criteria in Project Brief.
        </p>

        {criteria.length ? (
          criteria.map((r, i) => (
            <div className="wf-line" key={i}>
              {text(r.criterion || r.description || r)}
            </div>
          ))
        ) : (
          <Empty>No saved acceptance criteria suggestions.</Empty>
        )}
      </Panel>

      <Panel title="Evidence guidance">
        <p className="muted">
          Suggested evidence for demonstrating requirement
          fulfilment. Evidence must be reviewed by a human.
        </p>

        {evidenceGuidance.length ? (
          evidenceGuidance.map((r, i) => (
            <details key={i}>
              <summary>
                {text(
                  r.requirement_title ||
                  r.requirement_code
                ) || `Suggestion ${i + 1}`}
              </summary>

              {r.evidence_pattern && (
                <p>
                  <strong>Expected evidence: </strong>
                  {text(r.evidence_pattern)}
                </p>
              )}

              <p>
                <strong>Suggested evidence types: </strong>
                {Array.isArray(r.suggested_evidence_types)
                  ? r.suggested_evidence_types.join(', ')
                  : text(r.suggested_evidence_types) ||
                    'Choose suitable evidence manually.'}
              </p>

              {r.limitations && (
                <small>
                  Limitations: {text(r.limitations)}
                </small>
              )}
            </details>
          ))
        ) : (
          <Empty>No saved evidence guidance.</Empty>
        )}
      </Panel>
    </>
  )
}