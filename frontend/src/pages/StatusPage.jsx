// 변환상태 화면 — 작업 목록 + 자동 새로고침(7초) + 다운로드/재시도
import { useEffect, useState } from 'react'
import { fetchJobs, retryJob } from '../api/client.js'

const POLL_MS = 7000

const STATUS_LABEL = {
  QUEUED: '대기',
  PROCESSING: '진행중',
  DONE: '완료',
  FAILED: '실패',
}

const STAGE_LABEL = {
  TRANSCRIBING: '변환중',
  SUMMARIZING: '요약중',
}

function fmtDate(iso) {
  if (!iso) return '-'
  const d = new Date(iso)
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function StatusBadge({ job }) {
  const cls = `badge ${job.status.toLowerCase()}`
  let text = STATUS_LABEL[job.status] ?? job.status
  if (job.status === 'PROCESSING' && job.stage) {
    text = `진행중 · ${STAGE_LABEL[job.stage] ?? job.stage}`
  }
  return <span className={cls}>{text}</span>
}

function Outputs({ job, onRetry, retrying }) {
  if (job.status === 'DONE') {
    if (job.outputs_deleted) return <span className="muted">보관기간 만료</span>
    return (
      <div className="downloads">
        <a className="dl" href={job.raw_txt_url}>RAW.txt</a>
        <a className="dl" href={job.raw_docx_url}>RAW.docx</a>
        <a className="dl" href={job.summary_txt_url}>요약.txt</a>
        <a className="dl" href={job.summary_docx_url}>요약.docx</a>
      </div>
    )
  }
  if (job.status === 'FAILED') {
    return (
      <div>
        <div className="error small">{job.error || '알 수 없는 오류'}</div>
        <button className="retry" disabled={retrying} onClick={() => onRetry(job.id)}>재시도</button>
      </div>
    )
  }
  return <span className="muted">-</span>
}

export default function StatusPage() {
  const [jobs, setJobs] = useState([])
  const [loadError, setLoadError] = useState(null)
  const [retryingId, setRetryingId] = useState(null)

  const load = async () => {
    try {
      setJobs(await fetchJobs())
      setLoadError(null)
    } catch (e) {
      setLoadError(e.message)
    }
  }

  useEffect(() => {
    load()
    const timer = setInterval(load, POLL_MS)
    return () => clearInterval(timer)
  }, [])

  const onRetry = async (jobId) => {
    setRetryingId(jobId)
    try {
      await retryJob(jobId)
      await load()
    } catch (e) {
      alert(e.message)
    } finally {
      setRetryingId(null)
    }
  }

  return (
    <section className="card">
      <div className="status-head">
        <h2>작업 목록</h2>
        <span className="muted">7초마다 자동 새로고침</span>
      </div>
      {loadError && <div className="error">{loadError}</div>}
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>작업명</th>
              <th>요청일시</th>
              <th>상태</th>
              <th>산출물</th>
            </tr>
          </thead>
          <tbody>
            {jobs.length === 0 && (
              <tr><td colSpan={4} className="muted center">등록된 작업이 없습니다.</td></tr>
            )}
            {jobs.map((job) => (
              <tr key={job.id}>
                <td>
                  <div>{job.job_name}</div>
                  <div className="muted small">{job.orig_filename}{job.emp_no ? ` · 사번 ${job.emp_no}` : ''}</div>
                </td>
                <td>{fmtDate(job.created_at)}</td>
                <td><StatusBadge job={job} /></td>
                <td><Outputs job={job} onRetry={onRetry} retrying={retryingId === job.id} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
