# 산출물 다운로드 — 토큰 검증 (job_id 추측 방지)
import hmac
import os

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Job

router = APIRouter(tags=["download"])


@router.get("/download/{job_id}/{token}/{filename}")
def download(job_id: str, token: str, filename: str, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job or not hmac.compare_digest(token, job.download_token):
        raise HTTPException(404, "파일을 찾을 수 없습니다.")
    if job.outputs_deleted:
        raise HTTPException(410, "보관기간(30일)이 지나 산출물이 삭제되었습니다.")

    # 해당 작업의 산출물 경로 중에서만 파일명 매칭 (경로 조작 방지)
    candidates = [
        p for p in (job.raw_txt_path, job.raw_docx_path, job.summary_txt_path, job.summary_docx_path)
        if p and os.path.basename(p) == filename
    ]
    if not candidates or not os.path.isfile(candidates[0]):
        raise HTTPException(404, "파일을 찾을 수 없습니다.")

    return FileResponse(candidates[0], filename=filename)
