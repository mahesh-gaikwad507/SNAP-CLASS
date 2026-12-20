import io
import os

import segno
import streamlit as st


def _app_domain():
    # APP_BASE_URL (see .env.example) overrides the deployed domain; falls back to the original app.
    try:
        base = st.secrets["APP_BASE_URL"]
    except Exception:
        base = os.environ.get("APP_BASE_URL", "snapclass-main.streamlit.app")
    return base.rstrip("/")


@st.dialog("Share Class Link")
def share_subject_dialog(subject_name, subject_code):
    app_domain = _app_domain()
    join_url = f"{app_domain}/?join-code={subject_code}"

    st.header("Scan to Join")

    qr = segno.make(join_url)

    out = io.BytesIO()

    qr.save(out, kind='png', scale=10, border=1)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown('### Copy Link')
        st.code(join_url, language="text")
        st.code(subject_code, language="text")
        st.info('Copy this link to share on Whatsapp or Email')

    with col2:
        st.markdown('### Scan to Join')
        st.image(out.getvalue(), caption='QRCODE for class joining')
