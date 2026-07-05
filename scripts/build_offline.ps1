# 온라인망(Windows 11) 오프라인 이미지 빌드 스크립트
# 사용법: PowerShell에서  .\scripts\build_offline.ps1
# 결과: .\dist\stt-images-<날짜>.tar (+ SHA256 체크섬) → USB로 폐쇄망 이관

$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

$stamp = Get-Date -Format "yyyyMMdd"
$outDir = "dist"
$tarFile = "$outDir\stt-images-$stamp.tar"

New-Item -ItemType Directory -Force -Path $outDir | Out-Null

Write-Host "=== 1/3 Docker 이미지 빌드 ===" -ForegroundColor Cyan
docker compose --profile dev build
if ($LASTEXITCODE -ne 0) { throw "이미지 빌드 실패" }

# 베이스/인프라 이미지도 함께 저장 (폐쇄망에서 pull 불가)
Write-Host "=== 2/3 이미지 저장 (docker save) ===" -ForegroundColor Cyan
docker pull redis:7-alpine
docker pull postgres:16-alpine
docker save `
    stt-web:latest `
    stt-api:latest `
    stt-mock:latest `
    redis:7-alpine `
    postgres:16-alpine `
    -o $tarFile
if ($LASTEXITCODE -ne 0) { throw "docker save 실패" }

Write-Host "=== 3/3 체크섬 생성 ===" -ForegroundColor Cyan
$hash = (Get-FileHash $tarFile -Algorithm SHA256).Hash
"$hash  $(Split-Path $tarFile -Leaf)" | Out-File -Encoding ascii "$tarFile.sha256"

Write-Host ""
Write-Host "완료: $tarFile" -ForegroundColor Green
Write-Host "체크섬: $hash"
Write-Host "USB에 다음 파일을 복사하세요:"
Write-Host "  - $tarFile (+.sha256)"
Write-Host "  - docker-compose.yml, .env.example, config\terms.yaml"
Write-Host "  - scripts\load_offline.sh, docs\폐쇄망_이관_체크리스트.md"
