# 워커 파이프라인 — 큐에서 실행되는 단일 작업 처리
# 전처리 → (청크) → STT → LLM 정리/요약 → 산출물 → 메일
import logging
import os
import shutil
from datetime import datetime, timezone

from app import storage
from app.config import settings
from app.db import SessionLocal
from app.models import Job, JobStage, JobStatus

from . import audio, llm, mailer, outputs, stt

logger = logging.getLogger(__name__)


def _setup_job_logger(job_id: str) -> logging.FileHandler:
    """작업별 처리 로그 파일 핸들러 (실패 원인 추적용)"""
    storage.ensure_dirs()
    handler = logging.FileHandler(storage.job_log_path(job_id), encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logging.getLogger().addHandler(handler)
    return handler


def _update(db, job: Job, **kwargs):
    for k, v in kwargs.items():
        setattr(job, k, v)
    db.commit()


def run_pipeline(job_id: str):
    db = SessionLocal()
    handler = _setup_job_logger(job_id)
    job = db.get(Job, job_id)
    if not job:
        logger.error("작업을 찾을 수 없음: %s", job_id)
        return
    try:
        logger.info("=== 파이프라인 시작: %s (%s) ===", job.job_name, job_id)
        _update(db, job, status=JobStatus.PROCESSING, stage=JobStage.TRANSCRIBING, error=None)

        work_dir = storage.job_work_dir(job_id)

        # 1) 오디오 정규화 + 필요 시 무음 기반 청크 분할
        chunks = audio.prepare_audio(job.source_path, work_dir, settings.stt_max_chunk_seconds)
        total_sec = audio.duration_seconds(os.path.join(work_dir, "normalized.wav"))

        # 2) VibeVoice-ASR 화자귀속 전사 (청크별 호출 + offset 보정)
        segments = stt.transcribe_chunks(settings.vibevoice_base_url, chunks)
        if not segments:
            raise RuntimeError("STT 결과가 비어 있습니다. 음성 구간이 감지되지 않았습니다.")
        raw_lines = outputs.segments_to_lines(segments)

        # 3) LLM 후처리 — 정리(RAW) + 안건별 요약
        _update(db, job, stage=JobStage.SUMMARIZING)
        client = llm.LlmClient(settings.llm_base_url, settings.llm_model)
        cleaned_lines = llm.clean_transcript(client, raw_lines)

        speakers = sorted({s["speaker"] for s in segments})
        overview = (
            f"- 요청일시: {job.created_at.strftime('%Y-%m-%d %H:%M')}\n"
            f"- 녹음 길이: {outputs.fmt_ts(total_sec)}\n"
            f"- 참석 화자 수: {len(speakers)}명 ({', '.join(speakers)})"
        )
        summary_text = llm.summarize(client, cleaned_lines, overview)

        # 4) 산출물 생성
        paths = outputs.build_outputs(storage.job_output_dir(job_id), job.job_name, cleaned_lines, summary_text)

        # 5) 완료 처리 + 메일 발송
        urls = {
            key: f"{settings.public_base_url}/download/{job.id}/{job.download_token}/{os.path.basename(p)}"
            for key, p in paths.items()
        }
        _update(
            db, job,
            status=JobStatus.DONE, stage=None,
            raw_txt_path=paths["raw_txt"], raw_docx_path=paths["raw_docx"],
            summary_txt_path=paths["summary_txt"], summary_docx_path=paths["summary_docx"],
            finished_at=datetime.now(timezone.utc),
        )
        mailer.send_done(settings.smtp_host, settings.smtp_port, settings.smtp_from,
                         job.email, job.job_name, urls)

        # 6) 뒷정리 — 중간 산출물 삭제, 원본은 설정에 따라 보관/삭제
        shutil.rmtree(work_dir, ignore_errors=True)
        if not settings.keep_source_audio and job.source_path and os.path.isfile(job.source_path):
            os.remove(job.source_path)
            _update(db, job, source_path=None)

        logger.info("=== 파이프라인 완료: %s ===", job_id)

    except Exception as e:  # noqa: BLE001 — 모든 실패를 작업 실패로 기록
        logger.exception("파이프라인 실패: %s", job_id)
        reason = f"{type(e).__name__}: {e}"
        _update(db, job, status=JobStatus.FAILED, stage=None, error=reason,
                finished_at=datetime.now(timezone.utc))
        try:
            mailer.send_failed(settings.smtp_host, settings.smtp_port, settings.smtp_from,
                               job.email, job.job_name, reason)
        except Exception:
            logger.exception("실패 통보 메일 발송 중 오류")
    finally:
        logging.getLogger().removeHandler(handler)
        handler.close()
        db.close()
