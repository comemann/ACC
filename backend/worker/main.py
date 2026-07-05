# RQ 워커 엔트리포인트
# GPU 1장 공유 — 워커 프로세스 1개, 동시성 1 (큐 순차 처리)
# 부가로 보관기간(30일) 만료 산출물 정리 스레드를 함께 기동한다.
import logging
import threading

from redis import Redis
from rq import Queue, Worker

from app.config import settings
from app.db import Base, engine

from .retention import retention_loop

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def main():
    Base.metadata.create_all(bind=engine)

    t = threading.Thread(target=retention_loop, daemon=True, name="retention")
    t.start()

    conn = Redis.from_url(settings.redis_url)
    worker = Worker([Queue("stt", connection=conn)], connection=conn)
    worker.work(with_scheduler=False)


if __name__ == "__main__":
    main()
