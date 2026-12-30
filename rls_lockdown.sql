-- OPTIONAL hardening. Do the steps in this order, or the app will stop working.
--
-- 1) In Supabase: Project Settings -> API Keys -> copy the SECRET key.
-- 2) Put it in SUPABASE_KEY (.streamlit/secrets.toml locally, Secrets box on Streamlit Cloud).
--    Streamlit runs on the server, so this key never reaches the browser. NEVER commit it to GitHub.
-- 3) Restart / reboot the app and check it still works.
-- 4) Only then run this script.
--
-- With RLS on and no policies, the publishable key can no longer read or write anything.
-- The secret key bypasses RLS, so the app keeps working.

alter table teachers          enable row level security;
alter table students          enable row level security;
alter table subjects          enable row level security;
alter table subject_students  enable row level security;
alter table attendance_logs   enable row level security;
alter table attendance_sessions enable row level security;
alter table face_templates    enable row level security;

-- Views run with the view owner's rights by default; make them respect RLS of the caller.
alter view session_summary set (security_invoker = true);
