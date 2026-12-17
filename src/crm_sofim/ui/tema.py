"""Tema visual do CRM, baseado no design system da Apple."""
import html
from datetime import date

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

CSS_PAGINA = """
<style>
.block-container {
    max-width: 100%;
    padding: 4rem 3rem 2rem 3rem;
}
.cabecalho-pagina .sobretitulo {
    font-size: 11px;
    letter-spacing: 0.8px;
    text-transform: uppercase;
    color: #0066cc;
    font-weight: 600;
    margin-bottom: 4px;
}
.cabecalho-pagina h1 { margin: 0 0 4px 0; }
.cabecalho-pagina p { color: #6e6e73; margin: 0 0 16px 0; font-size: 15px; }

.cabecalho-tabela {
    display: flex;
    gap: 1rem;
    align-items: center;
    font-size: 12px;
    color: #6e6e73;
    font-weight: 500;
    padding: 12px 16px;
    background: #f5f5f7;
    border-radius: 11px;
    margin-top: 8px;
}
.celula { padding: 10px 0; font-size: 15px; color: #1d1d1f; }
.celula-forte { padding: 10px 0; font-size: 15px; color: #1d1d1f; font-weight: 600; }
.celula-nome {
    padding: 6px 0 6px 16px;
    font-size: 15px;
    color: #1d1d1f;
    font-weight: 600;
    line-height: 1.2;
}
.celula-sub { font-size: 12px; color: #6e6e73; font-weight: 400; }
.vazio { color: #6e6e73; padding: 20px 16px; font-size: 14px; }

[class*="st-key-atualizar_lista"] button {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 4px 6px !important;
    min-height: 0 !important;
    color: #6e6e73 !important;
    border-radius: 8px !important;
}
[class*="st-key-atualizar_lista"] button:hover {
    background: rgba(0, 0, 0, 0.06) !important;
    color: #1d1d1f !important;
}
</style>
"""


def aplicar_tema() -> None:
    """Injeta o CSS do tema na página atual."""
    st.markdown(CSS, unsafe_allow_html=True)


def aplicar_css_pagina() -> None:
    """Injeta o CSS base compartilhado pelas páginas de listagem."""
    st.markdown(CSS_PAGINA, unsafe_allow_html=True)


def texto_seguro(valor: object) -> str:
    """Escapa texto para HTML seguro e exibe travessão quando vazio."""
    texto = str(valor).strip() if valor is not None else ""
    return html.escape(texto) if texto else "—"


def formatar_moeda(valor: float) -> str:
    """Formata float no padrão monetário brasileiro."""
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def formatar_data(valor: object) -> str:
    """Converte data ISO (AAAA-MM-DD) ou objeto date para DD/MM/AAAA."""
    if isinstance(valor, date):
        return valor.strftime("%d/%m/%Y")
    texto = str(valor).strip() if valor is not None else ""
    if not texto:
        return "—"
    try:
        return date.fromisoformat(texto[:10]).strftime("%d/%m/%Y")
    except ValueError:
        return html.escape(texto)


def desenhar_cabecalho_pagina(sobretitulo: str, titulo: str, subtitulo: str) -> None:
    """Renderiza o bloco padrão de título das páginas do CRM."""
    st.markdown(
        f"<div class='cabecalho-pagina'>"
        f"<div class='sobretitulo'>{html.escape(sobretitulo)}</div>"
        f"<h1>{html.escape(titulo)}</h1>"
        f"<p>{html.escape(subtitulo)}</p>"
        f"</div>",
        unsafe_allow_html=True,
    )


def desenhar_cabecalho_tabela(colunas: list[float], rotulos: list[str]) -> None:
    """Renderiza o cabeçalho das tabelas com as mesmas proporções de st.columns."""
    colunas_html = "".join(
        f"<div style='flex:{peso};'>{html.escape(rotulo)}</div>"
        for peso, rotulo in zip(colunas, rotulos)
    )
    st.markdown(
        f"<div class='cabecalho-tabela'>{colunas_html}</div>",
        unsafe_allow_html=True,
    )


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
