import numpy as np

from src.pipelines.matching import identify_faces, match_against_gallery


def vec(*first, size=128):
    v = np.zeros(size)
    v[:len(first)] = first
    return v


def test_accepts_face_within_threshold():
    gallery = {1: [vec(1.0)], 2: [vec(0, 1.0)]}
    student, distance = match_against_gallery(vec(1.0, 0.1), gallery, threshold=0.6)
    assert student == 1
    assert 0 < distance < 0.2


def test_rejects_unknown_face():
    gallery = {1: [vec(1.0)], 2: [vec(0, 1.0)]}
    student, distance = match_against_gallery(vec(5.0, 5.0), gallery, threshold=0.6)
    assert student is None
    assert distance > 0.6


def test_picks_nearest_of_several_students():
    gallery = {1: [vec(1.0)], 2: [vec(1.3)], 3: [vec(9.0)]}
    student, _ = match_against_gallery(vec(1.25), gallery, threshold=0.6)
    assert student == 2


def test_student_with_several_templates_uses_the_closest():
    # Student 1 has a frontal and a side-angle template; the query resembles the side one.
    gallery = {1: [vec(0.0), vec(4.0)], 2: [vec(2.0)]}
    student, distance = match_against_gallery(vec(4.1), gallery, threshold=0.6)
    assert student == 1
    assert distance < 0.2


def test_ambiguous_match_is_rejected_when_margin_set():
    gallery = {1: [vec(1.00)], 2: [vec(1.02)]}
    query = vec(1.01)

    accepted, _ = match_against_gallery(query, gallery, threshold=0.6, margin=0.0)
    assert accepted in (1, 2)  # without a margin the closest one is taken

    rejected, _ = match_against_gallery(query, gallery, threshold=0.6, margin=0.1)
    assert rejected is None


def test_margin_does_not_reject_a_clear_winner():
    gallery = {1: [vec(1.0)], 2: [vec(3.0)]}
    student, _ = match_against_gallery(vec(1.05), gallery, threshold=0.6, margin=0.1)
    assert student == 1


def test_empty_gallery():
    assert match_against_gallery(vec(1.0), {}, threshold=0.6) == (None, None)
    assert match_against_gallery(vec(1.0), {1: []}, threshold=0.6) == (None, None)


def test_group_photo_one_unknown_face_does_not_affect_others():
    gallery = {1: [vec(1.0)], 2: [vec(0, 1.0)], 3: [vec(0, 0, 1.0)]}
    faces = [vec(1.0, 0.05), vec(0, 1.0, 0.05), vec(7.0, 7.0)]  # students 1, 2 and a stranger

    detected = identify_faces(faces, gallery, threshold=0.6)

    assert detected == {1: True, 2: True}


def test_same_student_in_two_faces_is_counted_once():
    gallery = {1: [vec(1.0)]}
    detected = identify_faces([vec(1.0), vec(1.0, 0.1)], gallery, threshold=0.6)
    assert detected == {1: True}


def test_no_faces_found():
    assert identify_faces([], {1: [vec(1.0)]}, threshold=0.6) == {}
