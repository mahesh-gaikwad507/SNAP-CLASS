"""Reads a setting from Streamlit secrets first, then environment variables, then a default."""
import os

import streamlit as st


def get_setting(key, default=None, required=False):
    try:
        if key in st.secrets:
            return st.secrets[key]
    except Exception:
        # No secrets file (local run without one, or a worker process): fall through to the environment
        pass

    if key in os.environ:
        return os.environ[key]

    if required:
        raise RuntimeError(
            f"Missing setting {key}. Add it to .streamlit/secrets.toml, to the Secrets box on "
            f"Streamlit Cloud, or to the environment."
        )
    return default
