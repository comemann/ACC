// 업로드 섹션 — 파일을 놓는 순간 필요한 입력만 펼쳐지고,
// 이메일·사번은 localStorage에 기억되어 재입력이 필요 없다.
// 페이지 어디에 끌어다 놓아도 업로드 영역이 반응한다.
import { useEffect, useRef, useState } from 'react'
import { uploadFile } from '../api/client.js'

const ALLOWED_EXT = ['mp4', 'wav', 'mp3']
const MAX_BYTES = 4 * 1024 * 1024 * 1024
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/

function validateFile(file) {
  const ext = file.name.split('.').pop().toLowerCase()
  if (!ALLOWED_EXT.includes(ext)) return 'MP4 · WAV · MP3 파일만 가능합니다'
  if (file.size > MAX_BYTES) return '최대 4GB까지 가능합니다'
  return null
}

function fmtSize(bytes) {
  if (bytes >= 1024 ** 3) return (bytes / 1024 ** 3).toFixed(2) + ' GB'
  if (bytes >= 1024 ** 2) return (bytes / 1024 ** 2).toFixed(1) + ' MB'
  return Math.ceil(bytes / 1024) + ' KB'
}

export default function UploadSection({ onSubmitted }) {
  const [file, setFile] = useState(null)
  const [email, setEmail] = useState(() => localStorage.getItem('stt.email') || '')
  const [empNo, setEmpNo] = useState(() => localStorage.getItem('stt.empNo') || '')
  const [jobName, setJobName] = useState('')
  const [dragging, setDragging] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [progress, setProgress] = useState(0)
  const [error, setError] = useState(null)
  const [doneMsg, setDoneMsg] = useState(null)
  const inputRef = useRef(null)

  // 페이지 전체 드래그 감지 → 어디에 놓아도 접수
  useEffect(() => {
    let depth = 0
    const enter = (e) => { e.preventDefault(); depth++; setDragging(true) }
    const over = (e) => e.preventDefault()
    const leave = (e) => { e.preventDefault(); if (--depth <= 0) { depth = 0; setDragging(false) } }
    const drop = (e) => {
      e.preventDefault()
      depth = 0
      setDragging(false)
      pickFile(e.dataTransfer.files?.[0])
    }
    window.addEventListener('dragenter', enter)
    window.addEventListener('dragover', over)
    window.addEventListener('dragleave', leave)
    window.addEventListener('drop', drop)
    return () => {
      window.removeEventListener('dragenter', enter)
      window.removeEventListener('dragover', over)
      window.removeEventListener('dragleave', leave)
      window.removeEventListener('drop', drop)
    }
  }, [])

  const pickFile = (f) => {
    if (!f) return
    const err = validateFile(f)
    if (err) { setError(err); return }
    setError(null)
    setDoneMsg(null)
    setFile(f)
  }

  const emailValid = EMAIL_RE.test(email.trim())
  const ready = file && emailValid && !uploading

  const submit = async () => {
    if (!ready) return
    setError(null)
    setUploading(true)
    setProgress(0)
    localStorage.setItem('stt.email', email.trim())
    localStorage.setItem('stt.empNo', empNo.trim())
    try {
      await uploadFile(file, { email: email.trim(), empNo: empNo.trim(), jobName: jobName.trim() }, setProgress)
      setDoneMsg(`접수 완료 — 변환이 끝나면 ${email.trim()} 으로 다운로드 링크를 보내드립니다`)
      setFile(null)
      setJobName('')
      onSubmitted()
    } catch (e) {
      setError(e.message)
    } finally {
      setUploading(false)
    }
  }

  return (
    <section className="card upload-card">
      {!file ? (
        <div
          className={dragging ? 'dropzone dragging' : 'dropzone'}
          onClick={() => inputRef.current?.click()}
        >
          <input
            ref={inputRef}
            type="file"
            accept=".mp4,.wav,.mp3"
            hidden
            onChange={(e) => { pickFile(e.target.files?.[0]); e.target.value = '' }}
          />
          <div className="drop-icon">📂</div>
          <strong>{dragging ? '여기에 놓으세요' : '회의 녹음파일을 끌어다 놓거나 클릭'}</strong>
          <div className="muted">MP4 · WAV · MP3 — 최대 4GB (4시간)</div>
        </div>
      ) : (
        <div className="selected">
          <div className="file-chip">
            <span className="file-name">🎧 {file.name}</span>
            <span className="muted">{fmtSize(file.size)}</span>
            {!uploading && (
              <button className="chip-x" title="파일 제거" onClick={() => setFile(null)}>✕</button>
            )}
          </div>

          <div className="form-row">
            <input
              type="email"
              className={email && !emailValid ? 'invalid' : ''}
              placeholder="이메일 (필수) — 완료 링크를 받을 주소"
              value={email}
              autoFocus={!email}
              onChange={(e) => setEmail(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && submit()}
              disabled={uploading}
            />
            <input
              type="text"
              placeholder="사번 (선택)"
              value={empNo}
              onChange={(e) => setEmpNo(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && submit()}
              disabled={uploading}
            />
          </div>
          <input
            type="text"
            placeholder={`작업명 (선택) — 비우면 "${file.name.replace(/\.[^.]+$/, '')}"`}
            value={jobName}
            onChange={(e) => setJobName(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && submit()}
            disabled={uploading}
          />

          {uploading ? (
            <div className="progress-wrap">
              <div className="progress-bar"><div className="progress-fill" style={{ width: `${progress}%` }} /></div>
              <div className="muted">업로드 중 {progress}%</div>
            </div>
          ) : (
            <button className="primary" disabled={!ready} onClick={submit}>
              {emailValid ? '변환 요청' : '이메일을 입력하세요'}
            </button>
          )}
        </div>
      )}

      {error && <div className="error">{error}</div>}
      {doneMsg && !file && <div className="success">{doneMsg}</div>}
    </section>
  )
}
