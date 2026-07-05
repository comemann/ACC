// 변환요청 화면 — Drag & Drop 업로드 + 요청 정보 입력
import { useRef, useState } from 'react'
import { uploadFile } from '../api/client.js'

const ALLOWED_EXT = ['mp4', 'wav', 'mp3']
const MAX_BYTES = 4 * 1024 * 1024 * 1024 // 4GB

function validateFile(file) {
  const ext = file.name.split('.').pop().toLowerCase()
  if (!ALLOWED_EXT.includes(ext)) return 'MP4, WAV, MP3 파일만 업로드할 수 있습니다.'
  if (file.size > MAX_BYTES) return '파일 크기는 최대 4GB까지 가능합니다.'
  return null
}

function fmtSize(bytes) {
  if (bytes >= 1024 ** 3) return (bytes / 1024 ** 3).toFixed(2) + ' GB'
  if (bytes >= 1024 ** 2) return (bytes / 1024 ** 2).toFixed(1) + ' MB'
  return Math.ceil(bytes / 1024) + ' KB'
}

export default function RequestPage({ onSubmitted }) {
  const [file, setFile] = useState(null)
  const [email, setEmail] = useState('')
  const [empNo, setEmpNo] = useState('')
  const [jobName, setJobName] = useState('')
  const [dragging, setDragging] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [progress, setProgress] = useState(0)
  const [error, setError] = useState(null)
  const inputRef = useRef(null)

  const pickFile = (f) => {
    if (!f) return
    const err = validateFile(f)
    if (err) { setError(err); setFile(null); return }
    setError(null)
    setFile(f)
  }

  const onDrop = (e) => {
    e.preventDefault()
    setDragging(false)
    pickFile(e.dataTransfer.files?.[0])
  }

  const submit = async () => {
    if (!file) { setError('음성파일을 선택해 주세요.'); return }
    if (!email.trim()) { setError('완료 통보를 받을 이메일을 입력해 주세요.'); return }
    setError(null)
    setUploading(true)
    setProgress(0)
    try {
      await uploadFile(file, { email: email.trim(), empNo: empNo.trim(), jobName: jobName.trim() }, setProgress)
      onSubmitted()
    } catch (e) {
      setError(e.message)
    } finally {
      setUploading(false)
    }
  }

  return (
    <section className="card">
      <div
        className={dragging ? 'dropzone dragging' : 'dropzone'}
        onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        onClick={() => inputRef.current?.click()}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".mp4,.wav,.mp3"
          hidden
          onChange={(e) => pickFile(e.target.files?.[0])}
        />
        {file ? (
          <div>
            <strong>{file.name}</strong>
            <div className="muted">{fmtSize(file.size)}</div>
          </div>
        ) : (
          <div>
            <div className="drop-icon">🎙️</div>
            <strong>회의 음성파일을 여기에 끌어다 놓으세요</strong>
            <div className="muted">또는 클릭하여 선택 — MP4 / WAV / MP3, 최대 4GB (최장 4시간)</div>
          </div>
        )}
      </div>

      <div className="form">
        <label>
          이메일 <span className="required">*</span>
          <input
            type="email"
            placeholder="완료 통보를 받을 사내 이메일"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </label>
        <label>
          사번 <span className="muted">(선택)</span>
          <input
            type="text"
            placeholder="요청자 식별용"
            value={empNo}
            onChange={(e) => setEmpNo(e.target.value)}
          />
        </label>
        <label>
          작업명 <span className="muted">(선택 — 미입력 시 파일명 사용)</span>
          <input
            type="text"
            placeholder="예: 2026_14차 리스크관리협의회_20260319"
            value={jobName}
            onChange={(e) => setJobName(e.target.value)}
          />
        </label>
      </div>

      {error && <div className="error">{error}</div>}

      {uploading ? (
        <div className="progress-wrap">
          <div className="progress-bar"><div className="progress-fill" style={{ width: `${progress}%` }} /></div>
          <div className="muted">업로드 중… {progress}%</div>
        </div>
      ) : (
        <button className="primary" onClick={submit}>변환요청</button>
      )}
    </section>
  )
}
