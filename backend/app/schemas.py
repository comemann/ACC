# API 요청/응답 스키마
import re
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, field_validator

from .config import settings

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def validate_email_address(email: str) -> str:
    """이메일 형식 + (설정 시) 사내 도메인 검증"""
    email = email.strip().lower()
    if not EMAIL_RE.match(email):
        raise ValueError("올바른 이메일 형식이 아닙니다.")
    domains = [d.strip().lower() for d in settings.allowed_email_domains.split(",") if d.strip()]
    if domains and email.split("@", 1)[1] not in domains:
        raise ValueError(f"사내 이메일 주소만 사용할 수 있습니다. (허용 도메인: {', '.join(domains)})")
    return email


class UploadInitRequest(BaseModel):
    filename: str
    size: int

    @field_validator("filename")
    @classmethod
    def check_extension(cls, v: str) -> str:
        allowed = {e.strip().lower() for e in settings.allowed_extensions.split(",")}
        ext = v.rsplit(".", 1)[-1].lower() if "." in v else ""
        if ext not in allowed:
            raise ValueError(f"허용되지 않는 파일 형식입니다. (허용: {settings.allowed_extensions.upper()})")
        return v

    @field_validator("size")
    @classmethod
    def check_size(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("파일 크기가 올바르지 않습니다.")
        if v > settings.max_upload_bytes:
            raise ValueError("파일 크기가 최대 허용치(4GB)를 초과했습니다.")
        return v


class UploadInitResponse(BaseModel):
    upload_id: str
    chunk_size: int


class UploadCompleteRequest(BaseModel):
    email: str
    emp_no: Optional[str] = None
    job_name: Optional[str] = None

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        return validate_email_address(v)


class JobOut(BaseModel):
    id: str
    job_name: str
    email: str
    emp_no: Optional[str]
    orig_filename: str
    status: str
    stage: Optional[str]
    error: Optional[str]
    created_at: datetime
    finished_at: Optional[datetime]
    outputs_deleted: bool
    # 완료 건 다운로드 URL (토큰 포함)
    raw_txt_url: Optional[str] = None
    raw_docx_url: Optional[str] = None
    summary_txt_url: Optional[str] = None
    summary_docx_url: Optional[str] = None

    class Config:
        from_attributes = True
