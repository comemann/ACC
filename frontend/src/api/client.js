// 백엔드 API 클라이언트 — 청크 업로드 + 작업 조회
const CHUNK_FALLBACK = 8 * 1024 * 1024

async function jsonOrThrow(resp) {
  if (!resp.ok) {
    let detail = `요청 실패 (HTTP ${resp.status})`
    try {
      const body = await resp.json()
      if (typeof body.detail === 'string') detail = body.detail
      else if (Array.isArray(body.detail) && body.detail[0]?.msg) detail = body.detail[0].msg
    } catch { /* 본문 없음 */ }
    throw new Error(detail)
  }
  return resp.json()
}

// 파일을 청크로 나눠 업로드. onProgress(0~100) 콜백으로 진행률 통보.
export async function uploadFile(file, { email, empNo, jobName }, onProgress) {
  const init = await jsonOrThrow(await fetch('/api/uploads/init', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ filename: file.name, size: file.size }),
  }))

  const chunkSize = init.chunk_size || CHUNK_FALLBACK
  const totalChunks = Math.ceil(file.size / chunkSize)

  for (let i = 0; i < totalChunks; i++) {
    const blob = file.slice(i * chunkSize, Math.min((i + 1) * chunkSize, file.size))
    await jsonOrThrow(await fetch(`/api/uploads/${init.upload_id}/chunks/${i}`, {
      method: 'PUT',
      body: blob,
    }))
    onProgress(Math.round(((i + 1) / totalChunks) * 95)) // 병합 전 95%까지
  }

  const done = await jsonOrThrow(await fetch(`/api/uploads/${init.upload_id}/complete`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, emp_no: empNo || null, job_name: jobName || null }),
  }))
  onProgress(100)
  return done.job_id
}

export async function fetchJobs() {
  return jsonOrThrow(await fetch('/api/jobs'))
}

export async function retryJob(jobId) {
  return jsonOrThrow(await fetch(`/api/jobs/${jobId}/retry`, { method: 'POST' }))
}
