import streamlit as st


def style_background_home():

    st.markdown("""
        <style>

                .stApp {
                    background: #5865F2 !important;
                }

                .stApp div[data-testid="stColumn"]{
                    background-color:#E0E3FF !important;
                    padding:2.5rem !important;
                    border-radius: 5rem !important;
                    }
        </style>

                """
            , unsafe_allow_html=True)


def style_background_dashboard():

    st.markdown("""
        <style>

                .stApp {
                    background: #E0E3FF !important;
                }

        </style>

                """
            , unsafe_allow_html=True)


def style_base_layout():

    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Climate+Crisis:YEAR@1979&display=swap');
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@100..900&display=swap');


         /* Hide Top Bar of streamlit */

            #MainMenu, footer, header {
                visibility: hidden;
            }

            .block-container {
                padding-top:1.5rem !important;
            }

            h1 {
                font-family: 'Climate Crisis', sans-serif !important;
                font-size: 3.5rem !important;
                line-height:1.1 1important;
                margin-bottom:0rem !important;
            }


            h2 {
                font-family: 'Climate Crisis', sans-serif !important;
                font-size: 2rem !important;
                line-height:0.9 !important;
                margin-bottom:0rem !important;
            }

            h3, h4, p {
                font-family: 'Outfit', sans-serif;
            }


            button{
                border-radius: 1.5rem !important;
                background-color: #5865F2 !important;
                color: white !important;
                padding: 10px 20px !important;
                border: none !important;
                transition: transform 0.25s ease-in-out !important;
                }

            button[kind="secondary"]{
                border-radius: 1.5rem !important;
                background-color: #EB459E !important;
                color: white !important;
                padding: 10px 20px !important;
                border: none !important;
                transition: transform 0.25s ease-in-out !important;
                }

            button[kind="tertiary"]{
                border-radius: 1.5rem !important;
                background-color: black !important;
                color: white !important;
                padding: 10px 20px !important;
                border: none !important;
                transition: transform 0.25s ease-in-out !important;
                }

            button:hover{
                transform :scale(1.05)}

            /* Dark text everywhere the theme would otherwise make it white */
            .stApp [data-testid="stHeading"] h1,
            .stApp [data-testid="stHeading"] h2,
            .stApp [data-testid="stHeading"] h3,
            .stApp [data-testid="stHeading"] span,
            .stApp [data-testid="stWidgetLabel"] p,
            .stApp [data-testid="stText"],
            .stApp [data-testid="stCaptionContainer"],
            .stApp [data-testid="stCaptionContainer"] p {
                color: #000000 !important;
            }

            /* Plain markdown text; inline colours (logo text, footers) still win */
            .stApp [data-testid="stMarkdownContainer"] p,
            .stApp [data-testid="stMarkdownContainer"] li,
            .stApp [data-testid="stMarkdownContainer"] h1,
            .stApp [data-testid="stMarkdownContainer"] h2,
            .stApp [data-testid="stMarkdownContainer"] h3,
            .stApp [data-testid="stMarkdownContainer"] h4 {
                color: #000000;
            }

            /* Dialogs: white card with dark text */
            div[data-testid="stDialog"] div[role="dialog"] {
                background-color: #FFFFFF !important;
            }

            div[data-testid="stDialog"] [data-testid="stHeading"] h1,
            div[data-testid="stDialog"] [data-testid="stHeading"] h2,
            div[data-testid="stDialog"] [data-testid="stHeading"] h3,
            div[data-testid="stDialog"] [data-testid="stHeading"] span,
            div[data-testid="stDialog"] [data-testid="stWidgetLabel"] p,
            div[data-testid="stDialog"] [data-testid="stMarkdownContainer"] p,
            div[data-testid="stDialog"] [data-testid="stMarkdownContainer"] li,
            div[data-testid="stDialog"] [data-testid="stCaptionContainer"] p,
            div[data-testid="stDialog"] label {
                color: #000000 !important;
            }

            /* Button labels stay white on the coloured buttons */
            button, button *,
            button p, button span {
                color: white !important;
            }
        </style>

                """
            , unsafe_allow_html=True)
