# 산출물 보관기간 만료 자동 삭제 (기본 30일, RETENTION_DAYS로 설정)
import logging
import os
import shutil
import time
from datetime import datetime, timedelta, timezone

from app import storage
from app.config import settings
from app.db import SessionLocal
from app.models import Job, JobStatus

logger = logging.getLogger(__name__)

CHECK_INTERVAL_SECONDS = 3600  # 1시간 주기


def cleanup_expired():
    cutoff = datetime.now(timezone.utc) - timedelta(days=settings.retention_days)
    db = SessionLocal()
    try:
        expired = (
            db.query(Job)
            .filter(Job.status == JobStatus.DONE,
                    Job.outputs_deleted.is_(False),
                    Job.finished_at < cutoff)
            .all()
        )
        for job in expired:
            logger.info("보관기간 만료 산출물 삭제: %s (%s)", job.job_name, job.id)
            shutil.rmtree(storage.job_output_dir(job.id), ignore_errors=True)
            if job.source_path and os.path.isfile(job.source_path):
                os.remove(job.source_path)
                job.source_path = None
            job.outputs_deleted = True
        db.commit()
    finally:
        db.close()


def retention_loop():
    while True:
        try:
            cleanup_expired()
        except Exception:
            logger.exception("보관기간 정리 중 오류")
        time.sleep(CHECK_INTERVAL_SECONDS)
