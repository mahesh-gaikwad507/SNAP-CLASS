# Scaling SnapClass

The screens, flow and styling are unchanged. Only what runs underneath changed.

## Technologies: existing vs new

| Area | Existing (kept) | New (added) |
|---|---|---|
| UI | Streamlit | - |
| Database | Supabase / PostgreSQL | **pgvector** extension, HNSW index, SQL view, SQL function (RPC), extra indexes |
| Face recognition | dlib 128-d embeddings (`face_recognition_models`) | Per-subject gallery matching in numpy (replaces the global scikit-learn SVC), optional distance margin, photo downscaling |
| Face login | dlib embeddings | Nearest-face search inside Postgres with pgvector (`match_face`) instead of loading every student |
| Voice recognition | Resemblyzer + librosa | Per-segment error handling, optional remote inference |
| Attendance data | `attendance_logs` table | **`attendance_sessions`** table, unique `(session_id, student_id)`, idempotent save |
| Reports | pandas | Present/total counted in SQL (`session_summary` view), latest 200 sessions |
| AI compute | runs inside the Streamlit process | **FastAPI + Uvicorn** service in **Docker** (optional, off by default) |
| Security | bcrypt, Supabase | Optional **Row Level Security** lockdown with the server-side secret key |
| Quality | - | **pytest** unit tests |

## What each change fixes

1. **Face matching was global.** Every registration retrained one SVC over all students, and every login downloaded all embeddings.
   Now classroom attendance matches only the students enrolled in that subject (tens of faces), and login is one indexed query.
   There is nothing to retrain: a new face is searchable immediately.
2. **Several face samples per student** are supported by the data model (`face_templates`, many rows per student). The registration screen still takes one photo; adding more samples later needs no schema change.
3. **Attendance was identified by timestamp.** Now each run is a session. Pressing Confirm twice, or retrying after a network error, cannot create duplicates.
4. **Dashboards downloaded every log row.** Counts now come from the database.
5. **Heavy AI work blocked the web app.** With `AI_SERVICE_URL` set, the Streamlit app no longer imports dlib or PyTorch, and the AI service can be scaled on its own.

## Upgrade steps (in this order)

1. In Supabase SQL Editor run `schema_v2.sql` (choose **Run without RLS**). It is additive and safe to run more than once. Existing faces and attendance are migrated.
2. Deploy the new code (push to GitHub; Streamlit Cloud redeploys).
3. If anyone registered between steps 1 and 2, run `schema_v2.sql` again to migrate those faces.
4. Optional, later: run the AI service, and/or follow the steps at the top of `rls_lockdown.sql`.

## Optional: AI service

```bash
set AI_SERVICE_API_KEY=choose-a-long-random-value     # Windows cmd; use export on Mac/Linux
docker compose up --build
```

Then add to the app's secrets:

```toml
AI_SERVICE_URL = "http://localhost:8000"      # your deployed address in production
AI_SERVICE_API_KEY = "same-value-as-above"
```

To scale: run more containers behind a load balancer. Each Uvicorn worker loads its own copy of the models (memory), so prefer more containers over more workers.
Deploy it on a host with enough RAM (about 2 GB per container is a safe start). Streamlit Community Cloud cannot run it.

## Settings (all optional)

| Setting | Default | Meaning |
|---|---|---|
| `FACE_MATCH_THRESHOLD` | `0.6` | Maximum face distance accepted as a match |
| `FACE_MATCH_MARGIN` | `0.0` | If above 0, a face is rejected when the second-closest student is within this gap (ambiguous) |
| `FACE_MAX_IMAGE_SIDE` | `2400` | Photos larger than this many pixels are shrunk before detection. Lower is faster but can miss small, far-away faces. `0` turns it off |
| `AI_SERVICE_URL`, `AI_SERVICE_API_KEY` | unset | Use the remote AI service |

## Verified, and not verified

Verified here: 18 unit tests (matching logic and the data-layer calls), everything compiles and imports resolve, and the migration SQL (sessions, backfill of old attendance, unique constraint, view, idempotent re-run, duplicate rejection, the RLS script) was run on a real PostgreSQL 16.

Not verified here: the pgvector parts (`face_templates` vector column, HNSW index, `match_face`), the live app against Supabase, dlib and Resemblyzer, and the Docker image. Test FaceID login and a classroom photo after upgrading.

## Still to do for a real rollout

Consent and a delete-my-data option for biometrics, liveness checks (blink or a random spoken phrase), several photos at registration, teacher accounts tied to Supabase Auth instead of the custom login, error monitoring, and a staging project separate from production.
