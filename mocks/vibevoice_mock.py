# VibeVoice-ASR mock 서버 — 개발용
# 실제 API 스키마와 동일한 응답 형태를 목표로 하며,
# 실서버 전환 시 VIBEVOICE_BASE_URL 환경변수만 교체하면 된다.
#
# TODO: 실서버(http://172.20.4.203:8002)의 실제 스키마 확인 후 본 mock을 맞출 것.
#
# POST /transcribe (multipart: file=WAV)
# → {"duration": float, "segments": [{"start", "end", "speaker", "text"}]}
import random
import struct

from fastapi import FastAPI, UploadFile

app = FastAPI(title="VibeVoice-ASR Mock")

# 리스크관리협의회 상황을 흉내낸 샘플 발언들
SAMPLE_UTTERANCES = [
    "지금부터 리스크관리협의회를 시작하겠습니다.",
    "첫 번째 안건은 시장리스크 한도 조정 건입니다.",
    "VaR 한도 소진율이 전월 대비 12퍼센트 상승했습니다.",
    "파생상품 익스포저에 대한 스트레스 테스트 결과를 공유드리겠습니다.",
    "해당 안건은 원안대로 승인하는 것으로 하겠습니다.",
    "다음 안건은 신용리스크 관련 보고입니다.",
    "거래상대방 신용등급 하향에 따른 담보 추가 징구가 필요합니다.",
    "후속조치는 리스크관리부에서 다음 협의회까지 완료해 주시기 바랍니다.",
    "유동성커버리지비율은 규제 기준을 상회하고 있습니다.",
    "이상으로 금일 협의회를 마치겠습니다.",
]


def _wav_duration(data: bytes) -> float:
    """WAV 헤더에서 길이(초) 추출. 실패 시 60초로 간주."""
    try:
        # RIFF 헤더: byte rate는 offset 28, data 크기는 대략 전체-44
        byte_rate = struct.unpack_from("<I", data, 28)[0]
        return max(1.0, (len(data) - 44) / byte_rate)
    except Exception:
        return 60.0


@app.post("/transcribe")
async def transcribe(file: UploadFile):
    data = await file.read()
    duration = _wav_duration(data)

    rng = random.Random(len(data))  # 같은 파일 → 같은 결과 (재현성)
    num_speakers = rng.randint(2, 4)
    segments = []
    t = 0.0
    i = 0
    while t < duration - 3.0:
        seg_len = rng.uniform(4.0, 12.0)
        end = min(t + seg_len, duration)
        segments.append({
            "start": round(t, 2),
            "end": round(end, 2),
            "speaker": f"화자{rng.randint(1, num_speakers)}",
            "text": SAMPLE_UTTERANCES[i % len(SAMPLE_UTTERANCES)],
        })
        t = end + rng.uniform(0.2, 1.0)
        i += 1

    return {"duration": round(duration, 2), "segments": segments}


@app.get("/health")
def health():
    return {"status": "ok", "service": "vibevoice-asr-mock"}
