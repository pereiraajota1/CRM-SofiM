'''Tema visual do CRM, baseado no design system da Apple'''
import streamlit as st

FONTE = '-apple-system, BlinkMacSystemFont, "SF Pro Text", "Inter", system-ui, sans-serif'
FONTE_TITULO = '-apple-system, BlinkMacSystemFont, "SF Pro Display", "Inter", system-ui, sans-serif'

CSS = f"""
<style>
html, body, .stApp {{
    font-family: {FONTE};
    font-size: 17px;
    line-height: 1.47;
    letter-spacing: -0.374px;
    color: #1d1d1f;
}}
h1, h2, h3 {{
    font-family: {FONTE_TITULO};
    font-weight: 600;
    letter-spacing: -0.28px;
    line-height: 1.1;
}}
h1 {{ font-size: 40px; }}

[data-testid="stSidebar"] {{
    background: #f5f5f7;
    border-right: 1px solid #e0e0e0;
}}

.stButton > button,
[data-testid="stFormSubmitButton"] > button {{
    background: #0066cc;
    border: none;
    border-radius: 9999px;
    padding: 11px 22px;
    transition: transform 0.1s;
}}
.stButton > button p,
[data-testid="stFormSubmitButton"] > button p {{
    color: #ffffff;
    font-size: 17px;
    font-weight: 400;
}}
.stButton > button:active,
[data-testid="stFormSubmitButton"] > button:active {{
    transform: scale(0.95);
}}
.stButton > button:focus-visible,
[data-testid="stFormSubmitButton"] > button:focus-visible {{
    outline: 2px solid #0071e3;
}}

[data-testid="stForm"] {{
    background: #ffffff;
    border: 1px solid #e0e0e0;
    border-radius: 18px;
    padding: 24px;
}}
[data-testid="stMetric"] {{
    background: #f5f5f7;
    border-radius: 18px;
    padding: 24px;
}}
[data-testid="stDataFrame"] {{
    border: 1px solid #e0e0e0;
    border-radius: 18px;
    overflow: hidden;
}}
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="textarea"] {{
    border-radius: 11px;
}}

#MainMenu, footer {{ visibility: hidden; }}
</style>
"""


def aplicar_tema() -> None:
    """Injeta o CSS do tema na página atual."""
    st.markdown(CSS, unsafe_allow_html=True)
