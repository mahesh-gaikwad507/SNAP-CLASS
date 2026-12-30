import json
import uuid

import bcrypt
import numpy as np

from src.database.config import supabase

SESSION_PAGE_SIZE = 200


def hash_pass(pwd):
    return bcrypt.hashpw(pwd.encode(), bcrypt.gensalt()).decode()


def check_pass(pwd, hashed):
    return bcrypt.checkpw(pwd.encode(), hashed.encode())


def _vector_literal(values):
    # pgvector text format: [0.1,0.2,...]
    return "[" + ",".join(repr(float(v)) for v in values) + "]"


def _parse_vector(value):
    # PostgREST returns a pgvector column as a string like "[0.1,0.2]"
    if isinstance(value, str):
        return np.array(json.loads(value), dtype=float)
    return np.array(value, dtype=float)


# ---------------------------------------------------------------- teachers

def check_teacher_exists(username):
    # Returns True when the username is already taken
    response = supabase.table("teachers").select("username").eq("username", username).execute()
    return len(response.data) > 0


def create_teacher(username, password, name):
    data = {"username": username, "password": hash_pass(password), "name": name}
    response = supabase.table("teachers").insert(data).execute()
    return response.data


def teacher_login(username, password):
    response = supabase.table("teachers").select("*").eq("username", username).execute()
    if response.data:
        teacher = response.data[0]
        if check_pass(password, teacher['password']):
            return teacher
    return None


# ---------------------------------------------------------------- students and biometrics

def get_student_by_id(student_id):
    # Only the columns the app needs; never pull every student's embeddings just to log one in.
    response = supabase.table('students').select("student_id, name").eq("student_id", student_id).execute()
    return response.data[0] if response.data else None


def add_face_template(student_id, embedding):
    data = {"student_id": student_id, "embedding": _vector_literal(embedding)}
    response = supabase.table('face_templates').insert(data).execute()
    return response.data


def create_student(new_name, face_embedding=None, voice_embedding=None):
    data = {'name': new_name, "voice_embedding": voice_embedding}
    response = supabase.table('students').insert(data).execute()
    student = response.data[0] if response.data else None

    if student and face_embedding is not None:
        add_face_template(student['student_id'], face_embedding)

    return response.data


def match_face_global(embedding, threshold):
    """Closest registered face across all students, searched inside Postgres (pgvector HNSW index).
    Returns (student_id, distance), or (None, None) when nothing is within the threshold."""
    response = supabase.rpc('match_face', {
        'query_embedding': _vector_literal(embedding),
        'match_threshold': float(threshold),
    }).execute()

    if response.data:
        row = response.data[0]
        return int(row['matched_student_id']), float(row['distance'])
    return None, None


def get_subject_face_gallery(subject_id):
    """Face templates of only the students enrolled in this subject: {student_id: [np.ndarray, ...]}."""
    response = (
        supabase.table('subject_students')
        .select("student_id, students(face_templates(embedding))")
        .eq('subject_id', subject_id)
        .execute()
    )

    gallery = {}
    for row in response.data:
        student = row.get('students') or {}
        templates = [_parse_vector(t['embedding']) for t in student.get('face_templates', [])]
        if templates:
            gallery[int(row['student_id'])] = templates
    return gallery


def get_enrolled_students(subject_id, with_voice=False):
    columns = "student_id, name" + (", voice_embedding" if with_voice else "")
    response = (
        supabase.table('subject_students')
        .select(f"students({columns})")
        .eq('subject_id', subject_id)
        .execute()
    )
    return [row['students'] for row in response.data if row.get('students')]


# ---------------------------------------------------------------- subjects

def create_subject(subject_code, name, section, teacher_id):
    data = {"subject_code": subject_code, "name": name, "section": section, "teacher_id": teacher_id}
    response = supabase.table("subjects").insert(data).execute()
    return response.data


def get_teacher_subjects(teacher_id):
    # Counts are computed by the database; no attendance rows are downloaded.
    response = (
        supabase.table('subjects')
        .select("*, subject_students(count), attendance_sessions(count)")
        .eq("teacher_id", teacher_id)
        .execute()
    )
    subjects = response.data

    for sub in subjects:
        students = sub.pop('subject_students', None)
        sessions = sub.pop('attendance_sessions', None)
        sub['total_students'] = students[0].get('count', 0) if students else 0
        sub['total_classes'] = sessions[0].get('count', 0) if sessions else 0

    return subjects


def enroll_student_to_subject(student_id, subject_id):
    data = {'student_id': student_id, "subject_id": subject_id}
    response = supabase.table('subject_students').insert(data).execute()
    return response.data


def unenroll_student_to_subject(student_id, subject_id):
    response = (
        supabase.table('subject_students')
        .delete()
        .eq('student_id', student_id)
        .eq('subject_id', subject_id)
        .execute()
    )
    return response.data


def get_student_subjects(student_id):
    response = supabase.table('subject_students').select('*, subjects(*)').eq('student_id', student_id).execute()
    return response.data


# ---------------------------------------------------------------- attendance

def get_student_attendance(student_id):
    response = supabase.table('attendance_logs').select('subject_id, is_present').eq('student_id', student_id).execute()
    return response.data


def create_attendance(logs):
    """Save one attendance run as a session plus its per-student rows.

    Idempotent: the session key is derived from subject + timestamp, and (session, student) is unique,
    so pressing Confirm twice, or a retry after a network error, cannot create duplicates."""
    if not logs:
        return []

    subject_id = logs[0]['subject_id']
    timestamp = logs[0]['timestamp']
    session_key = str(uuid.uuid5(uuid.NAMESPACE_URL, f"snapclass|{subject_id}|{timestamp}"))

    supabase.table('attendance_sessions').upsert(
        {'session_key': session_key, 'subject_id': subject_id, 'created_at': timestamp},
        on_conflict='session_key',
        ignore_duplicates=True,
    ).execute()

    session = supabase.table('attendance_sessions').select('session_id').eq('session_key', session_key).execute()
    session_id = session.data[0]['session_id']

    rows = [{**log, 'session_id': session_id} for log in logs]
    response = supabase.table('attendance_logs').upsert(
        rows,
        on_conflict='session_id,student_id',
        ignore_duplicates=True,
    ).execute()
    return response.data


def get_session_summaries(teacher_id, limit=SESSION_PAGE_SIZE):
    """Most recent attendance sessions of this teacher with present/total counts (computed in SQL)."""
    subjects = (
        supabase.table('subjects')
        .select("subject_id, name, subject_code")
        .eq('teacher_id', teacher_id)
        .execute()
        .data
    )
    if not subjects:
        return []

    by_id = {s['subject_id']: s for s in subjects}

    rows = (
        supabase.table('session_summary')
        .select("*")
        .in_('subject_id', list(by_id.keys()))
        .order('created_at', desc=True)
        .limit(limit)
        .execute()
        .data
    )

    for row in rows:
        subject = by_id[row['subject_id']]
        row['subject_name'] = subject['name']
        row['subject_code'] = subject['subject_code']

    return rows
