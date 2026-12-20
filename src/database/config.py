import os

import streamlit as st

from supabase import create_client, Client


def _get_secret(key):
    # Streamlit secrets first (.streamlit/secrets.toml), environment variables as fallback.
    try:
        return st.secrets[key]
    except Exception:
        return os.environ[key]


supabase: Client = create_client(
    _get_secret("SUPABASE_URL"),
    _get_secret("SUPABASE_KEY")
)
