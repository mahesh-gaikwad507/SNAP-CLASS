"""SnapClass AI service: runs the face and voice models so the Streamlit app doesn't have to.

Endpoints (all except /health need the X-API-Key header):
  POST /face/embeddings   image file  -> {"embeddings": [[128 floats], ...]}
  POST /voice/embedding   audio file  -> {"embedding": [256 floats] | null}
  POST /voice/segments    audio file  -> {"embeddings": [[256 floats], ...]}   (one per speech segment)

Matching and database access stay in the Streamlit app; this service only turns pixels and sound into vectors.
"""
import hmac
import io
import os

import numpy as np
from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from PIL import Image

from src.pipelines import local_models

API_KEY = os.environ.get("AI_SERVICE_API_KEY", "")
MAX_SIDE = int(os.environ.get("FACE_MAX_IMAGE_SIDE", "2400"))
MAX_UPLOAD_BYTES = int(os.environ.get("MAX_UPLOAD_MB", "15")) * 1024 * 1024

app = FastAPI(title="SnapClass AI service")


def require_key(x_api_key: str = Header(default="")):
    # An empty AI_SERVICE_API_KEY rejects everything, so a misconfigured deploy is closed, not open.
    if not API_KEY or not hmac.compare_digest(x_api_key, API_KEY):
        raise HTTPException(status_code=401, detail="Invalid API key")


def read_upload(upload: UploadFile) -> bytes:
    data = upload.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File too large")
    if not data:
        raise HTTPException(status_code=400, detail="Empty file")
    return data


# These are plain `def` handlers on purpose: FastAPI runs them in a thread pool,
# so one slow image does not block other requests.

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/face/embeddings", dependencies=[Depends(require_key)])
def face_embeddings(image: UploadFile = File(...)):
    data = read_upload(image)
    try:
        image_np = np.array(Image.open(io.BytesIO(data)).convert("RGB"))
    except Exception:
        raise HTTPException(status_code=400, detail="Not a readable image")

    embeddings = local_models.face_embeddings(image_np, max_side=MAX_SIDE)
    return {"embeddings": [e.tolist() for e in embeddings]}


@app.post("/voice/embedding", dependencies=[Depends(require_key)])
def voice_embedding(audio: UploadFile = File(...)):
    data = read_upload(audio)
    try:
        return {"embedding": local_models.voice_embedding(data)}
    except Exception:
        raise HTTPException(status_code=422, detail="Could not process audio")


@app.post("/voice/segments", dependencies=[Depends(require_key)])
def voice_segments(audio: UploadFile = File(...)):
    data = read_upload(audio)
    try:
        return {"embeddings": local_models.voice_segment_embeddings(data)}
    except Exception:
        raise HTTPException(status_code=422, detail="Could not process audio")
