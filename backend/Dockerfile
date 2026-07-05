# API/워커 공용 이미지 — 폐쇄망 배포: 모든 의존성(ffmpeg 포함)을 빌드 시점에 번들
FROM python:3.12-slim

# ffmpeg: 오디오 정규화/무음분할용
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY worker ./worker

ENV PYTHONUNBUFFERED=1
# api: uvicorn / worker: python -m worker.main (docker-compose에서 command 지정)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
