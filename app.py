import streamlit as st
from crm_sofim.ui.tema import aplicar_tema
aplicar_tema()

from crm_sofim.services.sheets_service import SheetsService

st.set_page_config(page_title="CRM Sofim", page_icon="📋")
st.title("📋 CRM Sofim")

servico = SheetsService()
clientes = servico.listar("clientes")
st.metric("Clientes cadastrados", len(clientes))
