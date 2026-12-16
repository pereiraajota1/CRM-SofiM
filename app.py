"""Ponto de entrada do CRM Sofim: configura a página e monta a navegação."""
import streamlit as st

st.set_page_config(page_title="CRM Sofim", page_icon="📋", layout="wide")


def main() -> None:
    """Monta o menu lateral e executa a página escolhida."""
    paginas = [
        st.Page("pages/0_Home.py", title="Início", icon="🏠", default=True),
        st.Page("pages/1_Clientes.py", title="Clientes", icon="👥"),
        st.Page("pages/2_Orcamentos.py", title="Orçamentos", icon="📄"),
    ]
    st.navigation(paginas).run()


main()
