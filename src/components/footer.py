import streamlit as st

CREATOR_NAME = "Mahesh Gaikwad"


def footer_home():

    st.markdown(f"""
        <div style="margin-top:2rem; display:flex; gap:6px; justify-content:center; align-items:center">
        <p style="font-weight:bold; color:white;"> Created with ❤️ by </p>
        <p style="font-weight:bold; color:white;">{CREATOR_NAME}</p>
        </div>

                """, unsafe_allow_html=True)


def footer_dashboard():

    st.markdown(f"""
        <div style="margin-top:2rem; display:flex; gap:6px; justify-content:center; align-items:center">
        <p style="font-weight:bold; color:black;"> Created with ❤️ by </p>
        <p style="font-weight:bold; color:black;">{CREATOR_NAME}</p>
        </div>

                """, unsafe_allow_html=True)
