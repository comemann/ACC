# 작업 목록 조회 / 재시도 API
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..models import Job, JobStatus
from ..queue import enqueue_job
from ..schemas import JobOut

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


def _download_url(job: Job, filename: str) -> str:
    return f"{settings.public_base_url}/download/{job.id}/{job.download_token}/{filename}"


def to_out(job: Job) -> JobOut:
    out = JobOut.model_validate(job)
    if job.status == JobStatus.DONE and not job.outputs_deleted:
        import os
        if job.raw_txt_path:
            out.raw_txt_url = _download_url(job, os.path.basename(job.raw_txt_path))
        if job.raw_docx_path:
            out.raw_docx_url = _download_url(job, os.path.basename(job.raw_docx_path))
        if job.summary_txt_path:
            out.summary_txt_url = _download_url(job, os.path.basename(job.summary_txt_path))
        if job.summary_docx_path:
            out.summary_docx_url = _download_url(job, os.path.basename(job.summary_docx_path))
    return out


@router.get("", response_model=list[JobOut])
def list_jobs(limit: int = 100, db: Session = Depends(get_db)):
    jobs = db.query(Job).order_by(Job.created_at.desc()).limit(min(limit, 500)).all()
    return [to_out(j) for j in jobs]


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: str, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "작업을 찾을 수 없습니다.")
    return to_out(job)


@router.post("/{job_id}/retry", response_model=JobOut)
def retry_job(job_id: str, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "작업을 찾을 수 없습니다.")
    if job.status != JobStatus.FAILED:
        raise HTTPException(400, "실패한 작업만 재시도할 수 있습니다.")

    import os
    if not job.source_path or not os.path.isfile(job.source_path):
        raise HTTPException(400, "원본 음성파일이 이미 삭제되어 재시도할 수 없습니다. 다시 업로드해 주세요.")

    job.status = JobStatus.QUEUED
    job.stage = None
    job.error = None
    job.retry_count += 1
    db.commit()
    enqueue_job(job.id)
    return to_out(job)
