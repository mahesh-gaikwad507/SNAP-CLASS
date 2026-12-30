"""In-process face and voice models.

No Streamlit imports on purpose: the Streamlit app uses this in local mode, and the optional
FastAPI AI service (ai_service/) imports the very same code. Heavy libraries are imported lazily,
so a Streamlit deployment that uses the AI service does not need dlib or PyTorch at all."""
import io
from functools import lru_cache

import numpy as np
from PIL import Image


# ---------------------------------------------------------------- face

@lru_cache(maxsize=1)
def load_dlib_models():
    import dlib
    import face_recognition_models

    detector = dlib.get_frontal_face_detector()

    sp = dlib.shape_predictor(
        face_recognition_models.pose_predictor_model_location()
    )

    facerec = dlib.face_recognition_model_v1(
        face_recognition_models.face_recognition_model_location()
    )

    return detector, sp, facerec


def _limit_size(image_np, max_side):
    # Huge classroom photos make detection slow; shrink only above max_side (0 disables this).
    if not max_side:
        return image_np

    height, width = image_np.shape[:2]
    longest = max(height, width)
    if longest <= max_side:
        return image_np

    scale = max_side / longest
    resized = Image.fromarray(image_np).resize(
        (int(width * scale), int(height * scale)), Image.Resampling.LANCZOS
    )
    return np.array(resized)


def face_embeddings(image_np, max_side=2400):
    detector, sp, facerec = load_dlib_models()

    image_np = _limit_size(image_np, max_side)
    faces = detector(image_np, 1)

    encodings = []

    for face in faces:
        shape = sp(image_np, face)
        face_descriptor = facerec.compute_face_descriptor(image_np, shape, 1)  # 128-d embedding

        encodings.append(np.array(face_descriptor))
    return encodings


# ---------------------------------------------------------------- voice

@lru_cache(maxsize=1)
def load_voice_encoder():
    from resemblyzer import VoiceEncoder

    return VoiceEncoder()


def voice_embedding(audio_bytes):
    import librosa
    from resemblyzer import preprocess_wav

    encoder = load_voice_encoder()

    audio, _ = librosa.load(io.BytesIO(audio_bytes), sr=16000)
    wav = preprocess_wav(audio)
    return encoder.embed_utterance(wav).tolist()


def voice_segment_embeddings(audio_bytes, min_seconds=0.5, top_db=30):
    """Split a classroom recording on silence and embed each speech segment."""
    import librosa
    from resemblyzer import preprocess_wav

    encoder = load_voice_encoder()

    audio, sr = librosa.load(io.BytesIO(audio_bytes), sr=16000)
    segments = librosa.effects.split(audio, top_db=top_db)

    embeddings = []

    for start, end in segments:
        if (end - start) < sr * min_seconds:
            continue
        try:
            wav = preprocess_wav(audio[start:end])
            embeddings.append(encoder.embed_utterance(wav).tolist())
        except Exception:
            # One unusable segment must not throw away the rest of the recording
            continue

    return embeddings
