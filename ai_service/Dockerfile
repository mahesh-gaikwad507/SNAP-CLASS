# Build from the project root:  docker build -f ai_service/Dockerfile -t snapclass-ai .
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

# git: face_recognition_models is installed from GitHub; build-essential: webrtcvad (used by resemblyzer);
# libsndfile1 + ffmpeg: audio decoding for librosa
RUN apt-get update \
    && apt-get install -y --no-install-recommends git build-essential libsndfile1 ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY ai_service/requirements.txt /app/ai_service/requirements.txt
RUN pip install --no-cache-dir -r /app/ai_service/requirements.txt

COPY src/pipelines/local_models.py /app/src/pipelines/local_models.py
COPY ai_service/main.py /app/ai_service/main.py

EXPOSE 8000

# Each worker loads its own copy of the models (memory!). Scale out with more containers rather than more workers.
CMD ["uvicorn", "ai_service.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
