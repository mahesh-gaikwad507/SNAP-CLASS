# SnapClass - Making Attendance faster using AI

Streamlit + Supabase attendance app. Students log in with their face, teachers run attendance from
classroom photos (face recognition) or a classroom recording (voice recognition), and students join
subjects with a code or a QR link.

## Flow

- **Home**: pick Student Portal or Teacher Portal.
- **Student**: FaceID login via camera. Unknown face -> register a profile (name, optional voice sample).
  Dashboard lists enrolled subjects with Total / Attended counts, an Enroll dialog (subject code) and Unenroll.
  Opening `/?join-code=CODE` shows the Quick Enrollment dialog after login.
- **Teacher**: username/password login or register. Three tabs:
  - *Take Attendance*: choose subject, add photos (camera or upload), Run Face Analysis, or Use Voice Attendance.
    A review dialog lets you Discard or Confirm & Save.
  - *Manage Subjects*: create subjects, Share Code dialog with link and QR.
  - *Attendance Records*: one row per attendance session with present / total.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # then fill SUPABASE_URL / SUPABASE_KEY
```

Run `schema.sql` in the Supabase SQL editor, then:

```bash
streamlit run app.py
```

Needs a recent Streamlit (uses `st.space`, `width='stretch'`) and Python 3.10+ (`match` statement).
Camera and microphone need HTTPS or localhost.

## Matching rules

- Face: dlib 128-d embeddings, linear SVC picks the candidate, accepted only if Euclidean distance <= 0.6.
- Voice: Resemblyzer embeddings, speech segments split on silence, cosine similarity >= 0.65.
