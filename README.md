# STT 회의록 변환 서비스

증권사 폐쇄망 내부에서 운영하는 **회의 음성파일 → 화자귀속 전사(RAW) + 안건별 요약** 서비스.
웹 UI에서 음성파일을 Drag & Drop 하면 백엔드가 STT 변환·요약을 수행하고,
완료 시 이메일로 다운로드 URL을 발송한다. (상세 명세: [CLAUDE.md](CLAUDE.md))

## 구성

| 컨테이너 | 역할 |
| --- | --- |
| `web` | nginx — React 정적파일 + API 리버스 프록시 (포트 8090) |
| `api` | FastAPI — 청크 업로드 / 작업 조회 / 다운로드(토큰) |
| `worker` | RQ 워커 — ffmpeg 전처리 → VibeVoice-ASR → qwen 정리·요약 → 산출물 → SMTP |
| `redis` | 작업큐 |
| `postgres` | 작업 메타데이터 |
| `mock-vibevoice` / `mock-vllm` / `mock-smtp` | 개발용 mock (프로필 `dev`) |

## 개발 환경 기동 (mock 사용)

```bash
docker network create pycharm_env_default   # 없으면 생성
docker compose --profile dev up -d --build
# 웹 UI: http://localhost:8090
```

mock 없이 프론트/백엔드만 로컬 실행하려면:

```bash
# 백엔드 (redis/postgres는 docker로)
cd backend && pip install -r requirements.txt
uvicorn app.main:app --reload            # API
python -m worker.main                    # 워커 (별도 터미널)

# 프론트엔드
cd frontend && npm install && npm run dev
```

## 운영 배포 (폐쇄망)

1. 온라인망(Windows 11)에서 `scripts\build_offline.ps1` 실행 → 이미지 tar 생성
2. USB로 폐쇄망 이관 → `scripts/load_offline.sh <tar>` 실행
3. 절차서: [docs/폐쇄망_이관_체크리스트.md](docs/폐쇄망_이관_체크리스트.md)

실서버 전환은 `.env` 의 `VIBEVOICE_BASE_URL`, `LLM_BASE_URL` 만 교체하면 된다
(운영 기동 시 `--profile dev` 를 빼면 mock 컨테이너는 뜨지 않음).

## 디렉터리

```
backend/app      FastAPI (업로드/작업/다운로드 API)
backend/worker   파이프라인 (전처리·STT·LLM·산출물·메일·보관정리)
frontend/        React/Vite 한국어 UI (단일 화면: 업로드 → 작업 현황)
mocks/           VibeVoice-ASR·vLLM·SMTP mock 서버
config/          용어사전 (terms.yaml)
scripts/         오프라인 빌드/적재 스크립트
docs/            폐쇄망 이관 체크리스트
```

## 미확정 사항 (TODO)

- VibeVoice-ASR 실제 API 스키마·최대 입력 길이 확인 → `STT_MAX_CHUNK_SECONDS` 및
  mock 스키마 보정 (`backend/worker/stt.py`, `mocks/vibevoice_mock.py`)
- 청크 간 화자 일관성: 임베딩 유사도 매칭 vs qwen 후처리 중 전략 확정 (`backend/worker/stt.py`)
