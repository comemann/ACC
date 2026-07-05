# FastAPI 백엔드 엔트리포인트
from fastapi import FastAPI

from . import storage
from .db import Base, engine
from .routes import download, jobs, uploads

app = FastAPI(title="STT 회의록 변환 서비스", docs_url="/api/docs", openapi_url="/api/openapi.json")


@app.on_event("startup")
def on_startup():
    storage.ensure_dirs()
    # 폐쇄망 단일 서비스이므로 마이그레이션 도구 없이 create_all 사용
    Base.metadata.create_all(bind=engine)


@app.get("/api/health")
def health():
    return {"status": "ok"}


app.include_router(uploads.router)
app.include_router(jobs.router)
app.include_router(download.router)
