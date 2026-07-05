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
# 일부는 실제 STT처럼 영문 약어를 한글 발음으로 오인식한 표기를 포함
# (브이에이알, 엘씨알, 익스포져 등) → LLM 교정 단계 검증용
SAMPLE_UTTERANCES = [
    "지금부터 2026년 제14차 리스크관리협의회를 시작하겠습니다.",
    "첫 번째 안건은 의결사항으로 주식운용본부 시장리스크 한도 조정 건입니다.",
    "브이에이알 한도 소진율이 전월 대비 12퍼센트포인트 상승한 87퍼센트를 기록했습니다.",
    "장외파생상품 익스포져에 대한 스트레스 테스트 결과 최대 손실은 한도 이내로 산출되었습니다.",
    "델타와 베가 등 민감도 지표도 모두 관리 기준 이내입니다.",
    "해당 안건은 원안대로 승인하는 것으로 하겠습니다.",
    "두 번째 안건은 보고사항으로 신용리스크 현황입니다.",
    "거래상대방 신용등급 하향에 따라 씨에스에이 계약상 추가담보요구 즉 마진콜 가능성이 있습니다.",
    "담보 추가 징구와 네팅 적용 후 순익스포져 재산정이 필요합니다.",
    "피에프 브릿지론의 대손충당금 적립률도 재점검하겠습니다.",
    "후속조치는 리스크관리부에서 다음 협의회까지 완료해 주시기 바랍니다.",
    "세 번째로 유동성리스크 현황을 보고드리겠습니다.",
    "엘씨알은 112퍼센트로 규제 기준을 상회하고 있고 전단채 차환도 정상적으로 진행 중입니다.",
    "다만 이엘에스 조기상환 규모 증가에 따른 자금 소요를 모니터링하고 있습니다.",
    "엔씨알 등 규제자본 비율은 경영실태평가 기준을 충족하고 있습니다.",
    "채무보증 한도 증액 건은 우발부채 영향 검토 후 차기 협의회에서 재상정하겠습니다.",
    "해당 안건은 보류로 처리하겠습니다.",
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
