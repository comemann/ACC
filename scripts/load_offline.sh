#!/usr/bin/env bash
# 폐쇄망(RHEL) 이미지 적재 + 서비스 기동 스크립트
# 사용법: ./load_offline.sh <stt-images-YYYYMMDD.tar>
set -euo pipefail

TAR_FILE="${1:?사용법: $0 <stt-images-YYYYMMDD.tar>}"

echo "=== 1/4 체크섬 검증 ==="
if [[ -f "${TAR_FILE}.sha256" ]]; then
    sha256sum -c "${TAR_FILE}.sha256"
else
    echo "경고: 체크섬 파일(${TAR_FILE}.sha256)이 없습니다. 검증을 건너뜁니다."
fi

echo "=== 2/4 이미지 적재 (docker load) ==="
docker load -i "${TAR_FILE}"

echo "=== 3/4 외부 네트워크 확인 ==="
if ! docker network inspect pycharm_env_default >/dev/null 2>&1; then
    echo "오류: 외부 네트워크 'pycharm_env_default' 가 없습니다."
    echo "      docker network create pycharm_env_default 로 생성하거나 인프라 담당자에게 확인하세요."
    exit 1
fi

echo "=== 4/4 서비스 기동 ==="
if [[ ! -f .env ]]; then
    echo "오류: .env 파일이 없습니다. .env.example 을 복사해 값을 채운 뒤 재실행하세요."
    exit 1
fi
docker compose up -d --no-build

echo ""
echo "완료. 상태 확인: docker compose ps"
echo "웹 UI: http://<서버IP>:$(grep -E '^WEB_PORT=' .env | cut -d= -f2 || echo 8090)"
