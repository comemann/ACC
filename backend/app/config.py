# 환경설정 — 모든 값은 환경변수로 주입 가능 (폐쇄망 배포 시 docker-compose에서 오버라이드)
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # 데이터베이스 / 큐
    database_url: str = "postgresql+psycopg2://stt:stt@postgres:5432/stt"
    redis_url: str = "redis://redis:6379/0"

    # 연동 서비스 (개발 시 mock, 배포 시 실서버 URL로 교체)
    vibevoice_base_url: str = "http://mock-vibevoice:8002"
    llm_base_url: str = "http://mock-vllm:8000/v1"
    llm_model: str = "qwen3.6-35b"
    llm_max_model_len: int = 16384

    # SMTP (배포 시 사내 메일서버 정보 주입 — 플레이스홀더)
    smtp_host: str = ""
    smtp_port: int = 25
    smtp_from: str = "stt-service@example.co.kr"
    smtp_user: str = ""        # 인증이 필요한 경우만
    smtp_password: str = ""
    smtp_starttls: bool = False

    # 서비스 외부 노출 URL (이메일 다운로드 링크 생성용)
    public_base_url: str = "http://localhost:8090"

    # 업로드 제약
    max_upload_bytes: int = 4 * 1024 * 1024 * 1024  # 4GB
    allowed_extensions: str = "mp4,wav,mp3"
    allowed_email_domains: str = ""  # 콤마 구분. 비어 있으면 형식 검증만 수행

    # 스토리지
    storage_dir: str = "/data"
    retention_days: int = 30           # 산출물 보관 기간
    keep_source_audio: bool = False    # 처리 후 원본 음성 보관 여부

    # STT 청크 전략
    # TODO: VibeVoice-ASR 실제 최대 입력 길이 확인 후 확정 (CLAUDE.md 8장 참조)
    stt_max_chunk_seconds: int = 900   # 청크 최대 길이 (초)

    class Config:
        env_prefix = ""


settings = Settings()
