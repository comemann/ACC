# 파일 스토리지 경로 관리 (로컬 볼륨 마운트)
import os

from .config import settings

UPLOAD_TMP_DIR = os.path.join(settings.storage_dir, "uploads_tmp")   # 청크 업로드 임시
SOURCE_DIR = os.path.join(settings.storage_dir, "sources")          # 원본 음성
WORK_DIR = os.path.join(settings.storage_dir, "work")               # 전처리 중간 산출물
OUTPUT_DIR = os.path.join(settings.storage_dir, "outputs")          # 최종 산출물
LOG_DIR = os.path.join(settings.storage_dir, "logs")                # 작업별 처리 로그


def ensure_dirs():
    for d in (UPLOAD_TMP_DIR, SOURCE_DIR, WORK_DIR, OUTPUT_DIR, LOG_DIR):
        os.makedirs(d, exist_ok=True)


def upload_tmp_path(upload_id: str) -> str:
    return os.path.join(UPLOAD_TMP_DIR, upload_id)


def source_path(job_id: str, filename: str) -> str:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "bin"
    return os.path.join(SOURCE_DIR, f"{job_id}.{ext}")


def job_work_dir(job_id: str) -> str:
    return os.path.join(WORK_DIR, job_id)


def job_output_dir(job_id: str) -> str:
    return os.path.join(OUTPUT_DIR, job_id)


def job_log_path(job_id: str) -> str:
    return os.path.join(LOG_DIR, f"{job_id}.log")
