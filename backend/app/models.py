# 작업(Job) 메타데이터 모델
import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import BigInteger, Boolean, Column, DateTime, Enum, Integer, String, Text

from .db import Base


class JobStatus(str, enum.Enum):
    """작업 상태 — UI 표기: 대기 / 진행중 / 완료 / 실패"""
    QUEUED = "QUEUED"          # 대기
    PROCESSING = "PROCESSING"  # 진행중
    DONE = "DONE"              # 완료
    FAILED = "FAILED"          # 실패


class JobStage(str, enum.Enum):
    """진행중 세부 단계 — UI 표기: 변환중 → 요약중"""
    TRANSCRIBING = "TRANSCRIBING"  # 변환중 (전처리 + STT)
    SUMMARIZING = "SUMMARIZING"    # 요약중 (LLM 정리·요약 + 산출물 생성)


def _uuid() -> str:
    return str(uuid.uuid4())


def _now():
    return datetime.now(timezone.utc)


class Job(Base):
    __tablename__ = "jobs"

    id = Column(String(36), primary_key=True, default=_uuid)
    job_name = Column(String(255), nullable=False)          # 작업명 (미입력 시 파일명)
    email = Column(String(255), nullable=False)             # 완료 통보 수신 주소
    emp_no = Column(String(32), nullable=True)              # 사번 (선택)

    orig_filename = Column(String(512), nullable=False)     # 원본 파일명
    file_size = Column(BigInteger, nullable=False, default=0)
    source_path = Column(String(1024), nullable=True)       # 업로드된 원본 경로

    status = Column(Enum(JobStatus), nullable=False, default=JobStatus.QUEUED)
    stage = Column(Enum(JobStage), nullable=True)           # 진행중일 때만 의미
    error = Column(Text, nullable=True)                     # 실패 사유
    retry_count = Column(Integer, nullable=False, default=0)

    download_token = Column(String(64), nullable=False)     # 다운로드 URL 토큰 (job_id 추측 방지)
    raw_txt_path = Column(String(1024), nullable=True)
    raw_docx_path = Column(String(1024), nullable=True)
    summary_txt_path = Column(String(1024), nullable=True)
    summary_docx_path = Column(String(1024), nullable=True)

    outputs_deleted = Column(Boolean, nullable=False, default=False)  # 보관기간 만료 삭제 여부

    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=_now, onupdate=_now)
    finished_at = Column(DateTime(timezone=True), nullable=True)
