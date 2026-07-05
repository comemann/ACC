// 단일 화면: 업로드(상단) → 작업 현황(하단)이 한 흐름으로 이어진다.
// 진행중 작업이 있으면 5초, 없으면 10초 간격으로 자동 새로고침.
import { useCallback, useEffect, useRef, useState } from 'react'
import UploadSection from './components/UploadSection.jsx'
import JobList from './components/JobList.jsx'
import { fetchJobs } from './api/client.js'

export default function App() {
  const [jobs, setJobs] = useState(null) // null = 최초 로딩 전
  const [loadError, setLoadError] = useState(null)
  const timerRef = useRef(null)

  const refresh = useCallback(async () => {
    try {
      setJobs(await fetchJobs())
      setLoadError(null)
    } catch (e) {
      setLoadError(e.message)
    }
  }, [])

  useEffect(() => {
    refresh()
  }, [refresh])

  useEffect(() => {
    const active = (jobs || []).some((j) => j.status === 'QUEUED' || j.status === 'PROCESSING')
    clearInterval(timerRef.current)
    timerRef.current = setInterval(refresh, active ? 5000 : 10000)
    return () => clearInterval(timerRef.current)
  }, [jobs, refresh])

  return (
    <div className="container">
      <header>
        <h1>🎙️ 회의록 변환</h1>
      </header>
      <UploadSection onSubmitted={refresh} />
      <JobList jobs={jobs} loadError={loadError} onChanged={refresh} />
    </div>
  )
}
