"""Ponto de entrada do CRM SofiM: configura a página e monta a navegação."""
import streamlit as st

from crm_sofim.services.auth_service import eh_admin, tela_login
from crm_sofim.services.sheets_service import SheetsService
from crm_sofim.ui.tema import aplicar_tema, desenhar_rodape_sidebar

st.set_page_config(page_title="CRM SofiM", page_icon="📋", layout="wide")


@st.cache_resource
def obter_servico() -> SheetsService:
    """Abre a conexão com a planilha uma vez só e reaproveita."""
    return SheetsService()


def main() -> None:
    """Monta a navegação autenticada ou exibe a tela de login."""
    servico = obter_servico()

    if not st.session_state.get("logado"):
        tela_login(servico)
        return

    paginas = [
        st.Page("pages/0_Home.py", title="Início", icon="🏠", default=True),
        st.Page("pages/1_Clientes.py", title="Clientes", icon="👥"),
        st.Page("pages/2_Orcamentos.py", title="Orçamentos", icon="📄"),
        st.Page("pages/3_Servicos.py", title="Serviços", icon="🛠️"),
        st.Page("pages/4_Contratos.py", title="Contratos", icon="📑"),
    ]

    if eh_admin():
        paginas.append(st.Page("pages/5_Usuarios.py", title="Usuários", icon="🔐"))

    navegacao = st.navigation(paginas)

    aplicar_tema()
    desenhar_rodape_sidebar()
    navegacao.run()


main()
