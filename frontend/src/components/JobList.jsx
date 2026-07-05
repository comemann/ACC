// 작업 현황 — 단계 스테퍼(대기→변환중→요약중→완료)로 진행 상황이 한눈에 보인다.
import { useState } from 'react'
import { retryJob } from '../api/client.js'

const STEPS = ['대기', '변환중', '요약중', '완료']

function stepIndex(job) {
  if (job.status === 'QUEUED') return 0
  if (job.status === 'PROCESSING') return job.stage === 'SUMMARIZING' ? 2 : 1
  if (job.status === 'DONE') return 3
  return -1 // FAILED
}

function fmtWhen(iso) {
  const d = new Date(iso)
  const diffMin = Math.floor((Date.now() - d.getTime()) / 60000)
  if (diffMin < 1) return '방금 전'
  if (diffMin < 60) return `${diffMin}분 전`
  const pad = (n) => String(n).padStart(2, '0')
  const sameDay = new Date().toDateString() === d.toDateString()
  const hm = `${pad(d.getHours())}:${pad(d.getMinutes())}`
  return sameDay ? `오늘 ${hm}` : `${d.getMonth() + 1}/${d.getDate()} ${hm}`
}

function Stepper({ job }) {
  const idx = stepIndex(job)
  if (idx < 0) return <span className="badge failed">실패</span>
  return (
    <div className="stepper">
      {STEPS.map((label, i) => (
        <span
          key={label}
          className={
            i < idx ? 'step past' : i === idx ? (idx === 3 ? 'step done' : 'step now') : 'step'
          }
        >
          {i === idx && idx !== 3 && <span className="pulse" />}
          {label}
        </span>
      ))}
    </div>
  )
}

function Outputs({ job, onRetry, retrying }) {
  if (job.status === 'DONE') {
    if (job.outputs_deleted) return <span className="muted">보관기간 만료</span>
    return (
      <div className="downloads">
        <a className="dl" href={job.raw_txt_url}>📄 전사문.txt</a>
        <a className="dl" href={job.raw_docx_url}>📄 전사문.docx</a>
        <a className="dl accent" href={job.summary_txt_url}>📋 요약.txt</a>
        <a className="dl accent" href={job.summary_docx_url}>📋 요약.docx</a>
      </div>
    )
  }
  if (job.status === 'FAILED') {
    return (
      <div>
        <div className="error small">{job.error || '알 수 없는 오류'}</div>
        <button className="retry" disabled={retrying} onClick={() => onRetry(job.id)}>
          {retrying ? '재시도 중…' : '↻ 재시도'}
        </button>
      </div>
    )
  }
  return <span className="muted">완료되면 이메일로도 발송됩니다</span>
}

export default function JobList({ jobs, loadError, onChanged }) {
  const [retryingId, setRetryingId] = useState(null)

  const onRetry = async (jobId) => {
    setRetryingId(jobId)
    try {
      await retryJob(jobId)
      onChanged()
    } catch (e) {
      alert(e.message)
    } finally {
      setRetryingId(null)
    }
  }

  if (jobs === null && !loadError) return null

  return (
    <section className="card">
      {loadError && <div className="error">{loadError}</div>}
      {jobs && jobs.length === 0 ? (
        <div className="empty muted">아직 요청한 작업이 없습니다 — 위에 파일을 올려 시작하세요</div>
      ) : (
        <div className="table-wrap">
          <table>
            <tbody>
              {(jobs || []).map((job) => (
                <tr key={job.id}>
                  <td className="col-name">
                    <div className="job-name">{job.job_name}</div>
                    <div className="muted small">
                      {fmtWhen(job.created_at)}
                      {job.emp_no ? ` · ${job.emp_no}` : ''} · {job.email}
                    </div>
                  </td>
                  <td className="col-step"><Stepper job={job} /></td>
                  <td className="col-out">
                    <Outputs job={job} onRetry={onRetry} retrying={retryingId === job.id} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
