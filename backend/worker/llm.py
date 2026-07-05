# qwen3.6-35b (vLLM, OpenAI 호환) 후처리 클라이언트
# max_model_len 16384 제약 → 전사문을 구간별로 나눠 3단계 처리
#   1차: 구간별 정리 (오탈자·비문 교정, 용어사전 적용, 내용 왜곡 금지)
#   2차: 구간별 요약
#   3차: 요약의 요약 (안건별 통합)
import logging
import os

import httpx
import yaml

logger = logging.getLogger(__name__)

LLM_TIMEOUT = httpx.Timeout(30.0, read=1800.0)

# 토큰≈문자 보수 추정: 한국어 1토큰 ≈ 1.5자. 컨텍스트 16384 중
# 프롬프트+출력 여유를 감안해 입력 구간을 약 6000자로 제한
SEGMENT_CHARS = 6000

TERMS_PATH = os.environ.get("TERMS_PATH", "/config/terms.yaml")


def load_terms() -> str:
    """용어사전(config/terms.yaml) → 프롬프트 삽입용 문자열"""
    try:
        with open(TERMS_PATH, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    except FileNotFoundError:
        return ""
    lines = []
    for wrong, right in (data.get("corrections") or {}).items():
        lines.append(f"- '{wrong}' → '{right}'")
    for term in (data.get("terms") or []):
        lines.append(f"- {term}")
    return "\n".join(lines)


class LlmClient:
    def __init__(self, base_url: str, model: str):
        self.base_url = base_url.rstrip("/")
        self.model = model

    def chat(self, system: str, user: str, max_tokens: int = 4096) -> str:
        resp = httpx.post(
            f"{self.base_url}/chat/completions",
            json={
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "temperature": 0.2,
                "max_tokens": max_tokens,
            },
            timeout=LLM_TIMEOUT,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]


def split_transcript(lines: list[str], max_chars: int = SEGMENT_CHARS) -> list[str]:
    """전사 라인들을 max_chars 이하 구간으로 분할 (라인 경계 유지)"""
    segments, buf, size = [], [], 0
    for line in lines:
        if size + len(line) > max_chars and buf:
            segments.append("\n".join(buf))
            buf, size = [], 0
        buf.append(line)
        size += len(line) + 1
    if buf:
        segments.append("\n".join(buf))
    return segments


CLEAN_SYSTEM = """당신은 증권사 리스크관리 회의록 전사문을 교정하는 전문가입니다.
아래 규칙을 반드시 지키세요.
1. 오탈자와 비문만 교정하고, 발언 내용을 절대 왜곡·요약·삭제하지 마세요.
2. `[HH:MM:SS] 화자N: 발언내용` 형식을 그대로 유지하세요.
3. 아래 용어사전을 우선 적용하세요.
{terms}
교정된 전사문만 출력하세요."""

SUMMARY_SYSTEM = """당신은 증권사 리스크관리 회의록 요약 전문가입니다.
주어진 회의 전사 구간에서 논의된 안건, 주요 논의내용, 결정사항, 후속조치를
한국어로 간결하게 정리하세요. 사실만 기재하고 추측하지 마세요."""

MERGE_SYSTEM = """당신은 증권사 리스크관리 회의록 요약 전문가입니다.
여러 구간별 요약을 통합하여 최종 회의록 요약을 작성하세요. 형식:

# 회의 요약
## 회의 개요
{overview}

## 안건별 요약
각 안건마다:
### 안건 N. (안건명)
- 논의내용:
- 결정사항:
- 후속조치:

동일 안건은 하나로 합치고, 중복을 제거하세요."""


def clean_transcript(client: LlmClient, lines: list[str]) -> list[str]:
    """1차: 구간별 정리 → 교정된 전체 라인 반환"""
    terms = load_terms()
    system = CLEAN_SYSTEM.format(terms=terms or "(용어사전 없음)")
    cleaned: list[str] = []
    segments = split_transcript(lines)
    for i, seg in enumerate(segments):
        logger.info("LLM 정리 %d/%d", i + 1, len(segments))
        out = client.chat(system, seg)
        cleaned.extend(l for l in out.splitlines() if l.strip())
    return cleaned


def summarize(client: LlmClient, cleaned_lines: list[str], overview: str) -> str:
    """2차: 구간별 요약 → 3차: 안건별 통합 요약"""
    segments = split_transcript(cleaned_lines)
    partials = []
    for i, seg in enumerate(segments):
        logger.info("LLM 구간 요약 %d/%d", i + 1, len(segments))
        partials.append(client.chat(SUMMARY_SYSTEM, seg))

    if len(partials) == 1:
        merged_input = partials[0]
    else:
        merged_input = "\n\n---\n\n".join(
            f"[구간 {i + 1} 요약]\n{p}" for i, p in enumerate(partials)
        )
    logger.info("LLM 통합 요약")
    return client.chat(MERGE_SYSTEM.format(overview=overview), merged_input, max_tokens=6144)
