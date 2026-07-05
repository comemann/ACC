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


def _load_yaml() -> dict:
    try:
        with open(TERMS_PATH, encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except FileNotFoundError:
        return {}


def _format_terms(data: dict) -> str:
    """표준 용어 목록 → 프롬프트 삽입용 문자열.

    terms 는 카테고리별 dict({카테고리: [용어…]}) 또는 단순 list 모두 지원.
    """
    terms = data.get("terms") or {}
    lines = []
    if isinstance(terms, dict):
        for category, items in terms.items():
            lines.append(f"[{category}]")
            lines.extend(f"- {t}" for t in (items or []))
    else:
        lines.extend(f"- {t}" for t in terms)
    return "\n".join(lines)


def load_corrections() -> str:
    """오인식 교정 규칙 → 프롬프트 삽입용 문자열 (전사 정리 단계에서 사용)"""
    data = _load_yaml()
    return "\n".join(f"- '{w}' → '{r}'" for w, r in (data.get("corrections") or {}).items())


def load_terms() -> str:
    """표준 용어 목록 → 프롬프트 삽입용 문자열 (정리·요약 단계 공통 사용)"""
    return _format_terms(_load_yaml())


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


# 도메인 배경 — 정리·요약 프롬프트 공통 삽입
DOMAIN_CONTEXT = """이 회의는 증권사(금융투자회사)의 리스크관리 회의입니다.
주요 논의 영역: 시장리스크(VaR·한도관리·스트레스 테스트), 신용리스크(거래상대방·익스포저·담보),
유동성리스크(LCR·자금조달), 운영리스크(내부통제·전산·금융사고),
규제자본(NCR·K-ICS·RWA), 금융상품(파생결합증권·장외파생·PF·채무보증) 및
리스크 한도의 부여·증액·감액·초과 승인 안건."""

CLEAN_SYSTEM = """당신은 증권사 리스크관리 회의록 전사문을 교정하는 전문가입니다.
{domain}

아래 규칙을 반드시 지키세요.
1. 오탈자와 비문만 교정하고, 발언 내용을 절대 왜곡·요약·삭제하지 마세요.
2. `[HH:MM:SS] 화자N: 발언내용` 형식을 그대로 유지하세요.
3. 아래 오인식 교정 규칙을 우선 적용하세요.
{corrections}
4. 아래 도메인 표준 용어의 표기를 따르세요. 특히 영문 약어(VaR, LCR, NCR, K-ICS 등)는
   한글 발음 표기 대신 약어로 통일하세요.
{terms}
5. 수치·퍼센트·bp·금액 등 숫자 정보는 임의로 바꾸지 마세요. 단위가 모호하면 들리는 대로 두세요.
교정된 전사문만 출력하세요."""

SUMMARY_SYSTEM = """당신은 증권사 리스크관리 회의록 요약 전문가입니다.
{domain}

주어진 회의 전사 구간에서 논의된 안건, 주요 논의내용, 결정사항, 후속조치를
한국어로 간결하게 정리하세요. 아래 사항을 지키세요.
1. 사실만 기재하고 추측하지 마세요.
2. 안건은 보고사항/의결사항 성격을 구분해 주세요 (예: 한도 조정 의결, 리스크 현황 보고).
3. 수치(한도 소진율, VaR, 비율, 금액, bp 등)는 요약에 반드시 보존하세요.
4. 결정사항은 원안 승인 / 조건부 승인 / 부결 / 보류 중 회의에서 언급된 표현으로 기재하세요.
5. 후속조치는 담당 부서와 기한이 언급된 경우 함께 기재하세요.
6. 아래 도메인 표준 용어의 표기를 따르세요.
{terms}"""

MERGE_SYSTEM = """당신은 증권사 리스크관리 회의록 요약 전문가입니다.
{domain}

여러 구간별 요약을 통합하여 최종 회의록 요약을 작성하세요. 형식:

# 회의 요약
## 회의 개요
{overview}

## 안건별 요약
각 안건마다:
### 안건 N. (안건명)
- 구분: (의결사항 / 보고사항)
- 논의내용:
- 결정사항: (원안 승인 / 조건부 승인 / 부결 / 보류 등 회의 표현 그대로)
- 후속조치: (담당 부서·기한 포함, 없으면 "없음")

동일 안건은 하나로 합치고, 중복을 제거하세요.
수치(한도 소진율, VaR, 비율, 금액 등)는 유지하고, 도메인 표준 용어 표기를 따르세요."""


def clean_transcript(client: LlmClient, lines: list[str]) -> list[str]:
    """1차: 구간별 정리 → 교정된 전체 라인 반환"""
    system = CLEAN_SYSTEM.format(
        domain=DOMAIN_CONTEXT,
        corrections=load_corrections() or "(교정 규칙 없음)",
        terms=load_terms() or "(용어사전 없음)",
    )
    cleaned: list[str] = []
    segments = split_transcript(lines)
    for i, seg in enumerate(segments):
        logger.info("LLM 정리 %d/%d", i + 1, len(segments))
        out = client.chat(system, seg)
        cleaned.extend(l for l in out.splitlines() if l.strip())
    return cleaned


def summarize(client: LlmClient, cleaned_lines: list[str], overview: str) -> str:
    """2차: 구간별 요약 → 3차: 안건별 통합 요약"""
    terms = load_terms() or "(용어사전 없음)"
    summary_system = SUMMARY_SYSTEM.format(domain=DOMAIN_CONTEXT, terms=terms)
    segments = split_transcript(cleaned_lines)
    partials = []
    for i, seg in enumerate(segments):
        logger.info("LLM 구간 요약 %d/%d", i + 1, len(segments))
        partials.append(client.chat(summary_system, seg))

    if len(partials) == 1:
        merged_input = partials[0]
    else:
        merged_input = "\n\n---\n\n".join(
            f"[구간 {i + 1} 요약]\n{p}" for i, p in enumerate(partials)
        )
    logger.info("LLM 통합 요약")
    return client.chat(MERGE_SYSTEM.format(domain=DOMAIN_CONTEXT, overview=overview),
                       merged_input, max_tokens=6144)
