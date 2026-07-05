// 메인 앱 — 변환요청 / 변환상태 두 화면 탭 전환
import { useState } from 'react'
import RequestPage from './pages/RequestPage.jsx'
import StatusPage from './pages/StatusPage.jsx'

export default function App() {
  const [tab, setTab] = useState('request')

  return (
    <div className="container">
      <header>
        <h1>STT 회의록 변환 서비스</h1>
        <p className="subtitle">회의 음성파일을 업로드하면 화자별 전사문과 안건별 요약을 이메일로 보내드립니다.</p>
      </header>

      <nav className="tabs">
        <button className={tab === 'request' ? 'tab active' : 'tab'} onClick={() => setTab('request')}>
          변환요청
        </button>
        <button className={tab === 'status' ? 'tab active' : 'tab'} onClick={() => setTab('status')}>
          변환상태
        </button>
      </nav>

      {tab === 'request'
        ? <RequestPage onSubmitted={() => setTab('status')} />
        : <StatusPage />}
    </div>
  )
}
