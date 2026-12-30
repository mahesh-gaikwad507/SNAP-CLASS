import numpy as np
import streamlit as st

from src.settings import get_setting
from src.pipelines import remote
from src.pipelines.matching import identify_faces
from src.database.db import match_face_global


def get_face_embeddings(image_np):
    if remote.is_enabled():
        try:
            return [np.array(e) for e in remote.face_embeddings(image_np)]
        except Exception:
            st.error('AI service unavailable')
            return []

    from src.pipelines import local_models

    max_side = int(get_setting('FACE_MAX_IMAGE_SIDE', 2400))
    return local_models.face_embeddings(image_np, max_side=max_side)


def train_classifier():
    # Kept so existing callers still work. There is no model to retrain any more:
    # new faces are searchable the moment their template is saved.
    return True


def predict_attendance(class_image_np, gallery=None):
    """Identify every face in an image.

    gallery given  -> classroom attendance: match only against that subject's enrolled students.
    gallery None   -> FaceID login: nearest registered face across everyone, searched in Postgres (pgvector).

    Returns (detected {student_id: True}, candidate ids, number of faces found), as before."""
    encodings = get_face_embeddings(class_image_np)

    threshold = float(get_setting('FACE_MATCH_THRESHOLD', 0.6))

    if gallery is None:
        detected = {}
        for encoding in encodings:
            student_id, _ = match_face_global(encoding, threshold)
            if student_id is not None:
                detected[student_id] = True
        return detected, [], len(encodings)

    margin = float(get_setting('FACE_MATCH_MARGIN', 0.0))
    detected = identify_faces(encodings, gallery, threshold, margin)
    return detected, sorted(gallery.keys()), len(encodings)
