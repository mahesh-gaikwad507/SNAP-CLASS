"""Pure matching logic (numpy only), kept free of Streamlit, dlib and the database so it is easy to test."""
import numpy as np


def match_against_gallery(encoding, gallery, threshold, margin=0.0):
    """Find which enrolled student a face belongs to.

    gallery: {student_id: [template embedding, ...]}  (a student may have several templates)
    Returns (student_id or None, best_distance or None).

    A face is accepted only if its closest student is within `threshold` AND, when `margin` > 0,
    the runner-up student is at least `margin` further away (otherwise the match is ambiguous)."""
    if not gallery:
        return None, None

    encoding = np.asarray(encoding, dtype=float)

    owners = []
    templates = []
    for student_id, student_templates in gallery.items():
        for template in student_templates:
            owners.append(student_id)
            templates.append(np.asarray(template, dtype=float))

    if not templates:
        return None, None

    distances = np.linalg.norm(np.vstack(templates) - encoding, axis=1)

    best_per_student = {}
    for student_id, distance in zip(owners, distances):
        if student_id not in best_per_student or distance < best_per_student[student_id]:
            best_per_student[student_id] = float(distance)

    ranked = sorted(best_per_student.items(), key=lambda item: item[1])
    best_id, best_distance = ranked[0]

    if best_distance > threshold:
        return None, best_distance

    if margin > 0 and len(ranked) > 1 and (ranked[1][1] - best_distance) < margin:
        return None, best_distance

    return best_id, best_distance


def identify_faces(encodings, gallery, threshold=0.6, margin=0.0):
    """Match every detected face. Returns {student_id: True} for students seen at least once."""
    detected = {}
    for encoding in encodings:
        student_id, _ = match_against_gallery(encoding, gallery, threshold, margin)
        if student_id is not None:
            detected[int(student_id)] = True
    return detected
