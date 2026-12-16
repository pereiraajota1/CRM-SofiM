'''Tema visual do CRM, baseado no design system da Apple'''
import html
import streamlit as st

from crm_sofim.services.auth_service import encerrar_sessao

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
[data-testid="stSidebarContent"] {{
    display: flex;
    flex-direction: column;
    height: 100vh;
}}
[data-testid="stSidebarUserContent"] {{
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: flex-end;
    padding-bottom: 1rem;
}}

/* Container flex único para alinhar nome e ícone na mesma linha */
[class*="st-key-rodape_sidebar_box"] {{
    display: flex !important;
    flex-direction: row !important;
    align-items: center !important;
    justify-content: space-between !important;
    width: 100% !important;
    gap: 8px !important;
}}
[class*="st-key-rodape_sidebar_box"] > div {{
    width: auto !important;
    margin: 0 !important;
}}
[class*="st-key-rodape_sidebar_box"] [data-testid="stMarkdownContainer"] p {{
    margin: 0 !important;
    padding: 0 !important;
    color: #6e6e73;
    font-size: 13px;
    line-height: 1;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    max-width: 165px;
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

/* Botão transparente de sair no rodapé da sidebar */
[class*="st-key-btn_sair_sidebar"] button {{
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 4px 6px !important;
    min-height: 0 !important;
    height: auto !important;
    color: #6e6e73 !important;
    border-radius: 8px !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
}}
[class*="st-key-btn_sair_sidebar"] button:hover {{
    background: rgba(0, 0, 0, 0.06) !important;
    color: #1d1d1f !important;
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


def desenhar_rodape_sidebar() -> None:
    """Exibe o nome do usuário e o ícone discreto de sair no pé da sidebar."""
    usuario = html.escape(st.session_state.get("usuario_nome", "Usuário"))
    with st.sidebar:
        with st.container(key="rodape_sidebar_box"):
            st.markdown(f"<span title='{usuario}'>{usuario}</span>", unsafe_allow_html=True)
            if st.button(
                "",
                icon=":material/logout:",
                key="btn_sair_sidebar",
                help="Sair da conta",
            ):
                encerrar_sessao()
