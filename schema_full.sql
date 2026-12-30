-- SnapClass full schema = original tables (part 1) + scaling upgrade (part 2).
-- Use this ONLY on a brand-new, empty Supabase project. If you already ran schema.sql, run schema_v2.sql alone.

-- ===== PART 1: schema.sql =====
-- SnapClass Supabase schema.
-- The reference repo does not ship a schema; this is inferred from every query in src/database/db.py
-- and the screens. Run it once in the Supabase SQL editor.

create table if not exists teachers (
    teacher_id bigint generated always as identity primary key,
    username   text unique not null,
    password   text not null,              -- bcrypt hash
    name       text not null
);

create table if not exists students (
    student_id      bigint generated always as identity primary key,
    name            text not null,
    face_embedding  jsonb,                 -- 128-d dlib descriptor
    voice_embedding jsonb                  -- 256-d Resemblyzer embedding (optional)
);

create table if not exists subjects (
    subject_id   bigint generated always as identity primary key,
    subject_code text unique not null,
    name         text not null,
    section      text not null,
    teacher_id   bigint not null references teachers(teacher_id) on delete cascade
);

create table if not exists subject_students (
    student_id bigint not null references students(student_id) on delete cascade,
    subject_id bigint not null references subjects(subject_id) on delete cascade,
    primary key (student_id, subject_id)
);

create table if not exists attendance_logs (
    log_id     bigint generated always as identity primary key,
    student_id bigint not null references students(student_id) on delete cascade,
    subject_id bigint not null references subjects(subject_id) on delete cascade,
    timestamp  timestamp not null,
    is_present boolean not null default false
);

create index if not exists idx_subjects_teacher on subjects(teacher_id);
create index if not exists idx_logs_subject on attendance_logs(subject_id);
create index if not exists idx_logs_student on attendance_logs(student_id);

-- ===== PART 2: schema_v2.sql =====
-- SnapClass scaling migration (run AFTER schema.sql). Safe to run more than once.
-- Run it in the Supabase SQL editor; choose "Run without RLS" if asked (see rls_lockdown.sql for security).

-- 1) pgvector: fast nearest-neighbour face search inside the database -------------------------------
create extension if not exists vector;

create table if not exists face_templates (
    template_id bigint generated always as identity primary key,
    student_id  bigint not null references students(student_id) on delete cascade,
    embedding   vector(128) not null,            -- dlib 128-d descriptor
    created_at  timestamptz not null default now()
);

create index if not exists idx_face_templates_student on face_templates(student_id);
create index if not exists idx_face_templates_hnsw
    on face_templates using hnsw (embedding vector_l2_ops);

-- Move the old single embedding (students.face_embedding, jsonb) into face_templates.
insert into face_templates (student_id, embedding)
select s.student_id, (s.face_embedding::text)::vector
from students s
where s.face_embedding is not null
  and not exists (select 1 from face_templates f where f.student_id = s.student_id);

-- Closest enrolled face to a query face, only if it is within the threshold (used by FaceID login).
create or replace function match_face(query_embedding vector(128), match_threshold float)
returns table (matched_student_id bigint, distance float)
language sql stable
as $$
    select t.sid, t.dist
    from (
        select f.student_id as sid, (f.embedding <-> query_embedding)::float as dist
        from face_templates f
        order by f.embedding <-> query_embedding
        limit 1
    ) t
    where t.dist <= match_threshold;
$$;

-- 2) Attendance sessions: one row per attendance run, duplicates impossible ----------------------------
create table if not exists attendance_sessions (
    session_id  bigint generated always as identity primary key,
    session_key uuid unique,                      -- makes "Confirm & Save" idempotent
    subject_id  bigint not null references subjects(subject_id) on delete cascade,
    created_at  timestamp not null default now()
);

alter table attendance_logs
    add column if not exists session_id bigint references attendance_sessions(session_id) on delete cascade;

-- Backfill: old logs become sessions, grouped by (subject, timestamp).
insert into attendance_sessions (subject_id, created_at)
select distinct l.subject_id, l.timestamp
from attendance_logs l
where l.session_id is null;

update attendance_logs l
set session_id = s.session_id
from attendance_sessions s
where l.session_id is null
  and s.subject_id = l.subject_id
  and s.created_at = l.timestamp;

do $$
begin
    if not exists (select 1 from pg_constraint where conname = 'uq_logs_session_student') then
        alter table attendance_logs
            add constraint uq_logs_session_student unique (session_id, student_id);
    end if;
end $$;

-- 3) Indexes for the queries the app runs -------------------------------------------------------------
create index if not exists idx_enroll_subject    on subject_students(subject_id);
create index if not exists idx_logs_session      on attendance_logs(session_id);
create index if not exists idx_sessions_subject  on attendance_sessions(subject_id, created_at desc);

-- 4) Summary view: present/total per session, computed in the database ---------------------------------
create or replace view session_summary as
select s.session_id,
       s.subject_id,
       s.created_at,
       count(l.log_id)                          as total_count,
       count(*) filter (where l.is_present)     as present_count
from attendance_sessions s
left join attendance_logs l on l.session_id = s.session_id
group by s.session_id, s.subject_id, s.created_at;
