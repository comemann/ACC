# 대용량 청크 업로드 API
# 흐름: init → (청크 N개 PUT) → complete(요청 정보 포함) → 작업 등록 + 큐 투입
import json
import os
import secrets
import shutil
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .. import storage
from ..config import settings
from ..db import get_db
from ..models import Job, JobStatus
from ..queue import enqueue_job
from ..schemas import UploadCompleteRequest, UploadInitRequest, UploadInitResponse

router = APIRouter(prefix="/api/uploads", tags=["uploads"])

CHUNK_SIZE = 8 * 1024 * 1024  # 8MB — 프론트엔드가 이 크기로 분할 업로드


def _meta_path(upload_id: str) -> str:
    return os.path.join(storage.upload_tmp_path(upload_id), "meta.json")


@router.post("/init", response_model=UploadInitResponse)
def init_upload(req: UploadInitRequest):
    storage.ensure_dirs()
    upload_id = str(uuid.uuid4())
    tmp_dir = storage.upload_tmp_path(upload_id)
    os.makedirs(tmp_dir, exist_ok=True)
    with open(_meta_path(upload_id), "w", encoding="utf-8") as f:
        json.dump({"filename": req.filename, "size": req.size}, f, ensure_ascii=False)
    return UploadInitResponse(upload_id=upload_id, chunk_size=CHUNK_SIZE)


@router.put("/{upload_id}/chunks/{index}")
async def put_chunk(upload_id: str, index: int, request: Request):
    tmp_dir = storage.upload_tmp_path(upload_id)
    if not os.path.isfile(_meta_path(upload_id)):
        raise HTTPException(404, "업로드 세션을 찾을 수 없습니다.")
    if index < 0:
        raise HTTPException(400, "청크 번호가 올바르지 않습니다.")

    # 스트리밍 수신 → 청크 파일 저장 (메모리 사용 최소화)
    chunk_path = os.path.join(tmp_dir, f"{index:08d}.part")
    written = 0
    with open(chunk_path, "wb") as f:
        async for data in request.stream():
            written += len(data)
            if written > CHUNK_SIZE * 2:
                f.close()
                os.remove(chunk_path)
                raise HTTPException(413, "청크 크기가 허용치를 초과했습니다.")
            f.write(data)
    return {"ok": True, "index": index, "size": written}


@router.post("/{upload_id}/complete")
def complete_upload(upload_id: str, req: UploadCompleteRequest, db: Session = Depends(get_db)):
    tmp_dir = storage.upload_tmp_path(upload_id)
    meta_file = _meta_path(upload_id)
    if not os.path.isfile(meta_file):
        raise HTTPException(404, "업로드 세션을 찾을 수 없습니다.")
    with open(meta_file, encoding="utf-8") as f:
        meta = json.load(f)

    # 청크 병합
    parts = sorted(p for p in os.listdir(tmp_dir) if p.endswith(".part"))
    if not parts:
        raise HTTPException(400, "업로드된 청크가 없습니다.")

    job_id = str(uuid.uuid4())
    src_path = storage.source_path(job_id, meta["filename"])
    os.makedirs(os.path.dirname(src_path), exist_ok=True)
    with open(src_path, "wb") as out:
        for part in parts:
            with open(os.path.join(tmp_dir, part), "rb") as pf:
                shutil.copyfileobj(pf, out)
    total = os.path.getsize(src_path)

    if total != meta["size"]:
        os.remove(src_path)
        raise HTTPException(400, f"파일 크기가 일치하지 않습니다. (수신 {total} / 예상 {meta['size']})")
    if total > settings.max_upload_bytes:
        os.remove(src_path)
        raise HTTPException(413, "파일 크기가 최대 허용치(4GB)를 초과했습니다.")

    shutil.rmtree(tmp_dir, ignore_errors=True)

    job = Job(
        id=job_id,
        job_name=(req.job_name or "").strip() or os.path.splitext(meta["filename"])[0],
        email=req.email,
        emp_no=(req.emp_no or "").strip() or None,
        orig_filename=meta["filename"],
        file_size=total,
        source_path=src_path,
        status=JobStatus.QUEUED,
        download_token=secrets.token_urlsafe(24),
    )
    db.add(job)
    db.commit()

    enqueue_job(job_id)
    return {"job_id": job_id}
