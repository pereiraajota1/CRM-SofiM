import streamlit as st
from crm_sofim.ui.tema import aplicar_tema
aplicar_tema()

from crm_sofim.models.cliente import Cliente
from crm_sofim.services.sheets_service import SheetsService


@st.cache_resource
def obter_servico() -> SheetsService:
    """Abre a conexão uma vez só e reaproveita."""
    return SheetsService()


servico = obter_servico()

st.title("👥 Clientes")

with st.form("form_cliente", clear_on_submit=True):
    st.subheader("Novo cliente")
    nome_empresa = st.text_input("Nome da empresa")
    razao_social = st.text_input("Razão social")
    documento = st.text_input("CPF ou CNPJ")
    responsavel = st.text_input("Responsável")
    telefone = st.text_input("Telefone")
    whatsapp = st.text_input("WhatsApp")
    email = st.text_input("E-mail")
    instagram = st.text_input("Instagram")
    rua = st.text_input("Rua")
    cidade = st.text_input("Cidade")
    cep = st.text_input("CEP")
    acesso_perfil = st.checkbox("Temos acesso ao perfil do cliente")
    enviado = st.form_submit_button("Salvar")

if enviado:
    try:
        novo_id = f"CLI-{len(servico.listar('clientes')) + 1:03d}"
        cliente = Cliente(
            id=novo_id,
            nome_empresa=nome_empresa,
            razao_social=razao_social,
            telefone=telefone,
            email=email,
            whatsapp=whatsapp,
            instagram=instagram,
            acesso_perfil=acesso_perfil,
            responsavel=responsavel,
            documento=documento,
            rua=rua,
            cidade=cidade,
            cep=cep,
        )
        servico.inserir("clientes", cliente.to_dict())
        st.success(f"Cliente {novo_id} salvo!")
    except ValueError as erro:
        st.error(str(erro))

st.subheader("Lista")
st.dataframe(servico.listar("clientes"), use_container_width=True)
