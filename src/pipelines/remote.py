"""Client for the optional AI service (ai_service/). Active only when AI_SERVICE_URL is set."""
import io

import requests
from PIL import Image

from src.settings import get_setting

TIMEOUT_SECONDS = 90


def is_enabled():
    return bool(get_setting('AI_SERVICE_URL'))


def _url(path):
    return get_setting('AI_SERVICE_URL').rstrip('/') + path


def _headers():
    return {'X-API-Key': get_setting('AI_SERVICE_API_KEY', '')}


def _post_file(path, field, filename, content, content_type):
    response = requests.post(
        _url(path),
        files={field: (filename, content, content_type)},
        headers=_headers(),
        timeout=TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return response.json()


def face_embeddings(image_np):
    buffer = io.BytesIO()
    Image.fromarray(image_np).convert('RGB').save(buffer, format='JPEG', quality=90)
    return _post_file('/face/embeddings', 'image', 'photo.jpg', buffer.getvalue(), 'image/jpeg')['embeddings']


def voice_embedding(audio_bytes):
    return _post_file('/voice/embedding', 'audio', 'audio.wav', audio_bytes, 'audio/wav')['embedding']


def voice_segments(audio_bytes):
    return _post_file('/voice/segments', 'audio', 'audio.wav', audio_bytes, 'audio/wav')['embeddings']
