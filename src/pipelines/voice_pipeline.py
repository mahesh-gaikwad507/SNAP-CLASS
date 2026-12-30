import numpy as np
import streamlit as st

from src.pipelines import remote


def get_voice_embedding(audio_bytes):
    try:
        if remote.is_enabled():
            return remote.voice_embedding(audio_bytes)

        from src.pipelines import local_models
        return local_models.voice_embedding(audio_bytes)
    except Exception:
        st.error('Voice recog error')
        return None


def identify_speaker(new_embedding, candidates_dict, threshold=0.65):
    if new_embedding is None or not candidates_dict:
        return None, 0.0

    new_embedding = np.asarray(new_embedding, dtype=float)

    best_sid = None
    best_score = -1.0

    for sid, stored_embedding in candidates_dict.items():
        if stored_embedding:
            similarity = np.dot(new_embedding, np.asarray(stored_embedding, dtype=float))
            if similarity > best_score:
                best_score = similarity
                best_sid = sid

    if best_score >= threshold:
        return best_sid, best_score

    return None, best_score


def process_bulk_audio(audio_bytes, candidates_dict, threshold=0.65):

    try:
        if remote.is_enabled():
            embeddings = remote.voice_segments(audio_bytes)
        else:
            from src.pipelines import local_models
            embeddings = local_models.voice_segment_embeddings(audio_bytes)
    except Exception:
        st.error('Bulk process error')
        return {}

    identified_results = {}

    for embedding in embeddings:
        sid, score = identify_speaker(embedding, candidates_dict, threshold)

        if sid:
            if sid not in identified_results or score > identified_results[sid]:
                identified_results[sid] = score

    return identified_results
