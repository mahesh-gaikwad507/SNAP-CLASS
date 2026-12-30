"""Data-layer tests against a recording stand-in for the Supabase client (no network, no real database)."""
import sys
import types

import numpy as np
import pytest


class FakeResult:
    def __init__(self, data):
        self.data = data


class FakeSupabase:
    """Records every chained call; execute() pops the next scripted response."""

    def __init__(self):
        self.responses = []
        self.calls = []
        self._current = []

    def queue(self, *responses):
        self.responses.extend(responses)

    def __getattr__(self, name):
        def method(*args, **kwargs):
            self._current.append((name, args, kwargs))
            return self
        return method

    def execute(self):
        self.calls.append(self._current)
        self._current = []
        return FakeResult(self.responses.pop(0) if self.responses else [])


@pytest.fixture
def db(monkeypatch):
    fake = FakeSupabase()

    config = types.ModuleType("src.database.config")
    config.supabase = fake
    monkeypatch.setitem(sys.modules, "src.database.config", config)

    if "bcrypt" not in sys.modules:
        try:
            import bcrypt  # noqa: F401
        except ImportError:
            monkeypatch.setitem(sys.modules, "bcrypt", types.ModuleType("bcrypt"))

    monkeypatch.delitem(sys.modules, "src.database.db", raising=False)
    import src.database.db as db_module

    yield db_module, fake

    monkeypatch.delitem(sys.modules, "src.database.db", raising=False)


LOGS = [
    {'student_id': 1, 'subject_id': 5, 'timestamp': '2026-12-30T10:00:00', 'is_present': True},
    {'student_id': 2, 'subject_id': 5, 'timestamp': '2026-12-30T10:00:00', 'is_present': False},
]


def find(calls, name):
    return [c for call in calls for c in call if c[0] == name]


def test_vector_roundtrip(db):
    module, _ = db
    literal = module._vector_literal([0.5, -1.25, 3.0])
    assert literal == "[0.5,-1.25,3.0]"
    assert np.allclose(module._parse_vector(literal), [0.5, -1.25, 3.0])
    assert np.allclose(module._parse_vector([1, 2]), [1.0, 2.0])


def test_create_attendance_is_idempotent_by_construction(db):
    module, fake = db

    fake.queue([], [{'session_id': 7}], [])
    module.create_attendance(LOGS)
    fake.queue([], [{'session_id': 7}], [])
    module.create_attendance(LOGS)  # "Confirm & Save" pressed twice

    session_upserts = [c for c in find(fake.calls, 'upsert') if 'session_key' in c[1][0]]
    assert len(session_upserts) == 2
    first, second = session_upserts
    assert first[1][0]['session_key'] == second[1][0]['session_key']          # same key both times
    assert first[2] == {'on_conflict': 'session_key', 'ignore_duplicates': True}

    log_upserts = [c for c in find(fake.calls, 'upsert') if isinstance(c[1][0], list)]
    assert all(c[2] == {'on_conflict': 'session_id,student_id', 'ignore_duplicates': True} for c in log_upserts)
    assert all(row['session_id'] == 7 for row in log_upserts[0][1][0])
    assert len(log_upserts[0][1][0]) == 2


def test_different_runs_get_different_session_keys(db):
    module, fake = db
    later = [{**log, 'timestamp': '2026-12-30T11:00:00'} for log in LOGS]

    fake.queue([], [{'session_id': 7}], [], [], [{'session_id': 8}], [])
    module.create_attendance(LOGS)
    module.create_attendance(later)

    keys = [c[1][0]['session_key'] for c in find(fake.calls, 'upsert') if isinstance(c[1][0], dict)]
    assert len(set(keys)) == 2


def test_create_attendance_with_no_rows_does_nothing(db):
    module, fake = db
    assert module.create_attendance([]) == []
    assert fake.calls == []


def test_teacher_subject_counts_come_from_embedded_counts(db):
    module, fake = db
    fake.queue([
        {'subject_id': 1, 'name': 'CNS', 'subject_students': [{'count': 42}], 'attendance_sessions': [{'count': 9}]},
        {'subject_id': 2, 'name': 'AI', 'subject_students': [], 'attendance_sessions': []},
    ])

    subjects = module.get_teacher_subjects(teacher_id=3)

    assert (subjects[0]['total_students'], subjects[0]['total_classes']) == (42, 9)
    assert (subjects[1]['total_students'], subjects[1]['total_classes']) == (0, 0)
    assert 'subject_students' not in subjects[0] and 'attendance_sessions' not in subjects[0]


def test_subject_gallery_skips_students_without_a_face(db):
    module, fake = db
    fake.queue([
        {'student_id': 1, 'students': {'face_templates': [{'embedding': '[1.0,2.0]'}, {'embedding': '[1.5,2.5]'}]}},
        {'student_id': 2, 'students': {'face_templates': []}},
    ])

    gallery = module.get_subject_face_gallery(subject_id=5)

    assert list(gallery) == [1]
    assert len(gallery[1]) == 2 and np.allclose(gallery[1][1], [1.5, 2.5])


def test_global_match_returns_none_when_nothing_close(db):
    module, fake = db
    fake.queue([])
    assert module.match_face_global([0.1] * 128, 0.6) == (None, None)

    fake.queue([{'matched_student_id': 4, 'distance': 0.31}])
    assert module.match_face_global([0.1] * 128, 0.6) == (4, 0.31)


def test_session_summaries_attach_subject_names_and_order_newest_first(db):
    module, fake = db
    fake.queue(
        [{'subject_id': 1, 'name': 'CNS', 'subject_code': 'CS101'}],
        [{'session_id': 9, 'subject_id': 1, 'created_at': '2026-12-30T10:00:00', 'present_count': 3, 'total_count': 4}],
    )

    rows = module.get_session_summaries(teacher_id=3)

    assert rows[0]['subject_name'] == 'CNS' and rows[0]['subject_code'] == 'CS101'
    assert ('order', ('created_at',), {'desc': True}) in find(fake.calls, 'order')
