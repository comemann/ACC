# Redis + RQ 작업큐 헬퍼
# GPU 1장 공유 환경 — 워커 동시성 1 (docker-compose에서 worker 1개만 기동)
from redis import Redis
from rq import Queue

from .config import settings

# 최장 4시간 파일 대응: 작업 타임아웃 6시간
JOB_TIMEOUT = 6 * 60 * 60

_redis = Redis.from_url(settings.redis_url)
stt_queue = Queue("stt", connection=_redis, default_timeout=JOB_TIMEOUT)


def enqueue_job(job_id: str):
    """워커의 파이프라인 실행 함수를 큐에 등록"""
    stt_queue.enqueue("worker.pipeline.run_pipeline", job_id, job_timeout=JOB_TIMEOUT)
