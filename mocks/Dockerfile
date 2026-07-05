# 개발용 mock 서버 공용 이미지 (VibeVoice-ASR / vLLM)
FROM python:3.12-slim

WORKDIR /srv
RUN pip install --no-cache-dir fastapi==0.115.5 "uvicorn[standard]==0.32.1" python-multipart==0.0.17 aiosmtpd==1.4.6

COPY vibevoice_mock.py vllm_mock.py smtp_mock.py ./

# docker-compose에서 command로 대상 mock 선택
CMD ["uvicorn", "vibevoice_mock:app", "--host", "0.0.0.0", "--port", "8002"]
