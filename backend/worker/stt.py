# VibeVoice-ASR 클라이언트 — 화자귀속 전사
#
# TODO: VibeVoice-ASR 실제 API 스키마 확인 후 요청/응답 필드 확정 (CLAUDE.md 5.2, 8장)
#       현재는 mock 서버와 합의된 스키마를 사용:
#       POST {base}/transcribe  (multipart: file)
#       → {"duration": float, "segments": [{"start": float, "end": float,
#                                            "speaker": "화자1", "text": "..."}]}
import logging
import os

import httpx

logger = logging.getLogger(__name__)

# STT 호출 타임아웃 — 장시간 청크 대응
STT_TIMEOUT = httpx.Timeout(30.0, read=3600.0)


def transcribe_file(base_url: str, wav_path: str) -> list[dict]:
    with open(wav_path, "rb") as f:
        resp = httpx.post(
            f"{base_url.rstrip('/')}/transcribe",
            files={"file": (os.path.basename(wav_path), f, "audio/wav")},
            timeout=STT_TIMEOUT,
        )
    resp.raise_for_status()
    data = resp.json()
    return data["segments"]


def transcribe_chunks(base_url: str, chunks: list[dict]) -> list[dict]:
    """청크별 STT 호출 후 타임스탬프 offset 보정 + 화자 라벨 전역 통일.

    화자 일관성 전략 (현재: 단순 라벨 유지):
      청크마다 화자 라벨이 리셋될 수 있으므로, 청크별 로컬 라벨을
      전역 라벨로 매핑해야 한다. 화자 임베딩이 응답에 포함되는지
      확인되기 전까지는 로컬 라벨을 그대로 사용한다.
    TODO: VibeVoice-ASR 실제 출력 스키마 확인 후
          (a) 화자 임베딩 유사도 매칭 또는 (b) qwen 후처리 중 택일하여 구현.
    """
    all_segments: list[dict] = []
    for i, chunk in enumerate(chunks):
        logger.info("STT 호출 %d/%d: %s", i + 1, len(chunks), chunk["path"])
        segments = transcribe_file(base_url, chunk["path"])
        for seg in segments:
            all_segments.append({
                "start": seg["start"] + chunk["offset"],
                "end": seg["end"] + chunk["offset"],
                "speaker": seg["speaker"],  # TODO: 전역 화자 ID 매핑 적용 지점
                "text": seg["text"],
            })
    all_segments.sort(key=lambda s: s["start"])
    return all_segments
