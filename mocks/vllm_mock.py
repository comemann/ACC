# vLLM (qwen3.6-35b) mock 서버 — OpenAI 호환 /v1/chat/completions
# 실서버 전환 시 LLM_BASE_URL 환경변수만 교체하면 된다.
#
# 동작: system 프롬프트 내용으로 요청 종류(정리/구간요약/통합요약)를 판별해
#       실제 스키마와 동일한 응답 형태로 그럴듯한 결과를 반환한다.
import time
import uuid

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="vLLM qwen3.6-35b Mock")


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    model: str = "qwen3.6-35b"
    messages: list[ChatMessage]
    temperature: float | None = None
    max_tokens: int | None = None


CANNED_SEGMENT_SUMMARY = """[안건] 시장리스크 한도 조정
- 논의내용: VaR 한도 소진율 전월 대비 12% 상승, 파생상품 익스포저 스트레스 테스트 결과 공유
- 결정사항: 시장리스크 한도 조정안 원안 승인
- 후속조치: 리스크관리부, 거래상대방 담보 추가 징구 (차기 협의회까지)"""

CANNED_FINAL_SUMMARY = """# 회의 요약

## 회의 개요
(mock 응답 — 실제 qwen3.6-35b 연동 시 회의 개요가 여기에 채워집니다)

## 안건별 요약

### 안건 1. 시장리스크 한도 조정
- 논의내용: VaR 한도 소진율이 전월 대비 12% 상승하였으며, 파생상품 익스포저 스트레스 테스트 결과가 공유됨
- 결정사항: 한도 조정안 원안 승인
- 후속조치: 없음

### 안건 2. 신용리스크 보고
- 논의내용: 거래상대방 신용등급 하향에 따른 리스크 점검
- 결정사항: 담보 추가 징구 추진
- 후속조치: 리스크관리부에서 차기 협의회까지 완료"""


@app.post("/v1/chat/completions")
def chat_completions(req: ChatRequest):
    system = next((m.content for m in req.messages if m.role == "system"), "")
    user = next((m.content for m in req.messages if m.role == "user"), "")

    if "교정" in system:
        # 정리 요청: 내용 왜곡 금지 원칙에 따라 입력을 그대로 반환
        content = user
    elif "통합" in system:
        content = CANNED_FINAL_SUMMARY
    else:
        content = CANNED_SEGMENT_SUMMARY

    return {
        "id": f"chatcmpl-{uuid.uuid4().hex[:24]}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": req.model,
        "choices": [{
            "index": 0,
            "message": {"role": "assistant", "content": content},
            "finish_reason": "stop",
        }],
        "usage": {
            "prompt_tokens": len(system + user) // 2,
            "completion_tokens": len(content) // 2,
            "total_tokens": len(system + user + content) // 2,
        },
    }


@app.get("/v1/models")
def models():
    return {"object": "list", "data": [{"id": "qwen3.6-35b", "object": "model", "owned_by": "mock"}]}


@app.get("/health")
def health():
    return {"status": "ok", "service": "vllm-mock"}
