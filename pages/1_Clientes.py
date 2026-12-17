"""Página de clientes do CRM SofiM: lista com busca, detalhes e cadastro."""
import html
from datetime import date

import streamlit as st

from crm_sofim.models.cliente import Cliente
from crm_sofim.services.auth_service import exigir_login
from crm_sofim.services.sheets_service import SheetsService, limpar_cache
from crm_sofim.ui.formatacao import (
    data_opcional_iso,
    digitos_com_zero,
    documento_para_edicao,
    esta_ativo,
    formatar_cep,
    formatar_documento,
    formatar_telefone,
    proximo_codigo,
    texto_puro,
    texto_seguro,
)
from crm_sofim.utils.validators import limpar_numeros

CSS_CLIENTES = """
<style>
.block-container { max-width: 100%; padding: 4rem 3rem 2rem 3rem; }
.cabecalho-pagina .sobretitulo {
    font-size: 11px; letter-spacing: 0.8px; text-transform: uppercase;
    color: #0066cc; font-weight: 600; margin-bottom: 4px;
}
.cabecalho-pagina h1 { margin: 0 0 4px 0; }
.cabecalho-pagina p { color: #6e6e73; margin: 0 0 16px 0; font-size: 15px; }
.cabecalho-tabela {
    display: flex; font-size: 12px; color: #6e6e73; font-weight: 500;
    padding: 12px 16px; background: #f5f5f7; border-radius: 11px;
    margin-top: 8px;
}
.cabecalho-tabela div { flex: 1; }
.cabecalho-tabela div:last-child { flex: 0 0 90px; }
.celula { padding: 10px 0; font-size: 15px; color: #1d1d1f; }
.acoes { text-align: right; padding: 10px 0; white-space: nowrap; }
.acoes span {
    display: inline-block; margin-left: 10px; padding: 4px 6px;
    border-radius: 8px; cursor: pointer; transition: background 0.15s;
}
.acoes span:hover { background: #e8f1fb; }
.vazio { color: #6e6e73; padding: 24px 16px; }
[class*="st-key-abrir_"] button {
    background: transparent; border: none; padding: 10px 0;
    min-height: 0; justify-content: flex-start; border-radius: 0;
}
[class*="st-key-abrir_"] button p {
    color: #1d1d1f; font-weight: 600; font-size: 15px; text-align: left;
}
[class*="st-key-abrir_"] button:hover { background: transparent; }
[class*="st-key-editar_"] button, [class*="st-key-excluir_"] button {
    background: transparent; border: none; padding: 4px 8px;
    min-height: 0; border-radius: 8px;
}
[class*="st-key-editar_"] button:hover, [class*="st-key-excluir_"] button:hover {
    background: #e8f1fb;
}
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
[class*="st-key-abrir_"] button:hover p { color: #1d1d1f; }
.rotulo-detalhe { font-size: 12px; color: #6e6e73; margin-bottom: 2px; }
.valor-detalhe { font-size: 16px; color: #1d1d1f; margin-bottom: 14px; }
</style>
"""

CAMPOS_DETALHE = (
    ("Nome da empresa", "nome_empresa"),
    ("Razão social", "razao_social"),
    ("CPF ou CNPJ", "documento"),
    ("Responsável", "responsavel"),
    ("Telefone", "telefone"),
    ("WhatsApp", "whatsapp"),
    ("E-mail", "email"),
    ("Instagram", "instagram"),
    ("Rua", "rua"),
    ("Cidade", "cidade"),
    ("CEP", "cep"),
    ("Acesso ao perfil", "acesso_perfil"),
)


@st.cache_resource
def obter_servico() -> SheetsService:
    """Abre a conexão com a planilha uma vez só e reaproveita."""
    return SheetsService()


def formatar_valor(chave: str, valor: object) -> str:
    """Formata um valor para a janela de detalhes conforme o tipo do campo."""
    if chave == "acesso_perfil":
        return "Sim" if texto_puro(valor).lower() in ("true", "sim", "1") else "Não"
    if chave in ("telefone", "whatsapp"):
        return formatar_telefone(valor)
    if chave == "documento":
        return formatar_documento(valor)
    if chave == "cep":
        return formatar_cep(valor)
    return texto_seguro(valor)


@st.dialog("Novo cliente", width="large")
def novo_cliente() -> None:
    """Abre a janela com o formulário completo de cadastro."""
    servico = obter_servico()
    with st.form("form_cliente"):
        linha1 = st.columns(3)
        nome_empresa = linha1[0].text_input("Nome da empresa")
        telefone = linha1[1].text_input("Telefone")
        rua = linha1[2].text_input("Rua")

        linha2 = st.columns(3)
        razao_social = linha2[0].text_input("Razão social")
        whatsapp = linha2[1].text_input("WhatsApp")
        cidade = linha2[2].text_input("Cidade")

        linha3 = st.columns(3)
        documento = linha3[0].text_input("CPF ou CNPJ")
        email = linha3[1].text_input("E-mail")
        cep = linha3[2].text_input("CEP")

        linha4 = st.columns(3)
        responsavel = linha4[0].text_input("Responsável")
        instagram = linha4[1].text_input("Instagram")
        with linha4[2]:
            st.write("")
            st.write("")
            acesso_perfil = st.checkbox("Temos acesso ao perfil do cliente")
        enviado = st.form_submit_button("Salvar")

    if enviado:
        try:
            novo_id = proximo_codigo(servico.listar("clientes"), "CLI")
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
            st.session_state["aviso"] = f"Cliente {novo_id} salvo!"
            st.rerun()
        except ValueError as erro:
            st.error(str(erro))


@st.dialog("Dados do cliente", width="large")
def detalhes_cliente(cliente: dict) -> None:
    """Abre a janela com todos os dados do cliente organizados em colunas."""
    colunas = st.columns(2)
    for posicao, (rotulo, chave) in enumerate(CAMPOS_DETALHE):
        with colunas[posicao % 2]:
            st.markdown(
                f"<div class='rotulo-detalhe'>{html.escape(rotulo)}</div>"
                f"<div class='valor-detalhe'>"
                f"{formatar_valor(chave, cliente.get(chave))}</div>",
                unsafe_allow_html=True,
            )


@st.dialog("Editar cliente", width="large")
def editar_cliente(cliente: dict) -> None:
    """Abre a janela de edição, já preenchida; id e data de cadastro ficam fixos."""
    id_cliente = texto_puro(cliente.get("id"))
    documento_atual = documento_para_edicao(cliente.get("documento"))
    with st.form(f"form_edicao_{id_cliente}"):
        fixos = st.columns(3)
        fixos[0].text_input("ID", value=id_cliente, disabled=True)
        fixos[1].text_input(
            "Data de cadastro",
            value=texto_puro(cliente.get("data_cadastro")),
            disabled=True,
        )
        linha1 = st.columns(3)
        nome_empresa = linha1[0].text_input(
            "Nome da empresa", value=texto_puro(cliente.get("nome_empresa"))
        )
        telefone = linha1[1].text_input(
            "Telefone", value=limpar_numeros(cliente.get("telefone"))
        )
        rua = linha1[2].text_input("Rua", value=texto_puro(cliente.get("rua")))

        linha2 = st.columns(3)
        razao_social = linha2[0].text_input(
            "Razão social", value=texto_puro(cliente.get("razao_social"))
        )
        whatsapp = linha2[1].text_input(
            "WhatsApp", value=limpar_numeros(cliente.get("whatsapp"))
        )
        cidade = linha2[2].text_input(
            "Cidade", value=texto_puro(cliente.get("cidade"))
        )

        linha3 = st.columns(3)
        documento_novo = linha3[0].text_input("CPF ou CNPJ", value=documento_atual)
        email = linha3[1].text_input("E-mail", value=texto_puro(cliente.get("email")))
        cep = linha3[2].text_input(
            "CEP", value=digitos_com_zero(cliente.get("cep"), 8)
        )

        linha4 = st.columns(3)
        responsavel = linha4[0].text_input(
            "Responsável", value=texto_puro(cliente.get("responsavel"))
        )
        instagram = linha4[1].text_input(
            "Instagram", value=texto_puro(cliente.get("instagram"))
        )
        with linha4[2]:
            st.write("")
            st.write("")
            acesso_perfil = st.checkbox(
                "Temos acesso ao perfil do cliente",
                value=formatar_valor("acesso_perfil", cliente.get("acesso_perfil"))
                == "Sim",
            )
        enviado = st.form_submit_button("Salvar alterações")

    if enviado:
        try:
            cadastro_iso = data_opcional_iso(cliente.get("data_cadastro"))
            validado = Cliente(
                id=id_cliente,
                nome_empresa=nome_empresa,
                razao_social=razao_social,
                telefone=telefone,
                email=email,
                whatsapp=whatsapp,
                instagram=instagram,
                acesso_perfil=acesso_perfil,
                responsavel=responsavel,
                documento=documento_novo,
                rua=rua,
                cidade=cidade,
                cep=cep,
                ativo=esta_ativo(cliente),
                data_cadastro=date.fromisoformat(cadastro_iso) if cadastro_iso else None,
            )
            obter_servico().atualizar("clientes", id_cliente, validado.to_dict())
            st.session_state["aviso"] = f"Cliente {validado.nome_empresa} atualizado!"
            st.rerun()
        except ValueError as erro:
            st.error(str(erro))


@st.dialog("Excluir cliente")
def confirmar_exclusao(cliente: dict) -> None:
    """Pede para digitar confirmo e, se bater, marca o cliente como inativo."""
    nome = texto_puro(cliente.get("nome_empresa")) or "este cliente"
    st.markdown(f"Você vai excluir **{nome}**. Ele some da lista, mas fica na planilha.")
    id_cliente = texto_puro(cliente.get("id"))
    with st.form(f"form_exclusao_{id_cliente}"):
        palavra = st.text_input(
            "Digite confirmo e aperte Enter", key=f"palavra_{id_cliente}"
        )
        enviado = st.form_submit_button("Excluir")
    if enviado:
        if palavra.strip().lower() != "confirmo":
            st.error("Digite exatamente: confirmo")
            return
        try:
            obter_servico().atualizar("clientes", id_cliente, {"ativo": False})
            st.session_state["aviso"] = f"Cliente {nome} excluído."
            st.rerun()
        except ValueError as erro:
            st.error(str(erro))


def filtrar(clientes: list[dict], busca: str) -> list[dict]:
    """Mantém só os clientes cujo nome, e-mail ou WhatsApp contém a busca."""
    termo = busca.strip().lower()
    if not termo:
        return clientes
    campos = ("nome_empresa", "email", "whatsapp")
    return [
        c for c in clientes
        if any(termo in texto_puro(c.get(campo)).lower() for campo in campos)
    ]


def desenhar_cabecalho() -> None:
    """Mostra o título da página e o botão de novo cliente."""
    esquerda, direita = st.columns([4, 1])
    with esquerda:
        st.markdown(
            "<div class='cabecalho-pagina'><div class='sobretitulo'>"
            "Gestão social</div><h1>Clientes</h1>"
            "<p>Organize os contatos e as organizações que trabalham com você.</p>"
            "</div>",
            unsafe_allow_html=True,
        )
    with direita:
        if st.button("➕ Novo cliente", width="stretch"):
            novo_cliente()


def desenhar_linha(cliente: dict, chave_linha: str) -> None:
    """Desenha uma linha da lista, com o nome clicável e os ícones com dica."""
    nome, email, whatsapp, acoes = st.columns([1, 1, 1, 0.4])
    if nome.button(
        texto_puro(cliente.get("nome_empresa")) or "—",
        key=f"abrir_{chave_linha}",
        type="tertiary",
    ):
        detalhes_cliente(cliente)
    email.markdown(
        f"<div class='celula'>{texto_seguro(cliente.get('email'))}</div>",
        unsafe_allow_html=True,
    )
    whatsapp.markdown(
        f"<div class='celula'>{formatar_telefone(cliente.get('whatsapp'))}</div>",
        unsafe_allow_html=True,
    )
    with acoes:
        icone_editar, icone_excluir = st.columns(2)
        if icone_editar.button("✏️", key=f"editar_{chave_linha}", help="Editar registro"):
            editar_cliente(cliente)
        if icone_excluir.button("🗑️", key=f"excluir_{chave_linha}", help="Excluir registro"):
            confirmar_exclusao(cliente)


def desenhar_lista(clientes: list[dict]) -> None:
    """Mostra o cartão com a busca e a lista de clientes."""
    with st.container(border=True):
        titulo, btn_atualizar, campo_busca = st.columns(
            [2.7, 0.3, 2], vertical_alignment="center"
        )
        titulo.markdown("**Todos os clientes**")
        if btn_atualizar.button(
            "",
            icon=":material/refresh:",
            key="atualizar_lista_clientes",
            help="Atualizar lista",
        ):
            limpar_cache()
            st.rerun()
        busca = campo_busca.text_input(
            "Buscar", placeholder="Buscar registros", label_visibility="collapsed"
        )
        st.markdown(
            "<div class='cabecalho-tabela'><div>Nome</div><div>E-mail</div>"
            "<div>WhatsApp</div><div></div></div>",
            unsafe_allow_html=True,
        )
        ativos = [c for c in clientes if esta_ativo(c)]
        encontrados = filtrar(ativos, busca)
        if not encontrados:
            st.markdown(
                "<div class='vazio'>Nenhum cliente encontrado.</div>",
                unsafe_allow_html=True,
            )
        chaves_vistas: dict[str, int] = {}
        for indice, cliente in enumerate(encontrados):
            base = texto_puro(cliente.get("id")) or f"idx_{indice}"
            ocorrencia = chaves_vistas.get(base, 0)
            chaves_vistas[base] = ocorrencia + 1
            chave_linha = base if ocorrencia == 0 else f"{base}_{ocorrencia}"
            desenhar_linha(cliente, chave_linha)


def main() -> None:
    """Monta a página de clientes inteira."""
    servico = obter_servico()
    exigir_login(servico)

    st.markdown(CSS_CLIENTES, unsafe_allow_html=True)

    if "aviso" in st.session_state:
        st.success(st.session_state.pop("aviso"))
    clientes = servico.listar("clientes")
    desenhar_cabecalho()
    desenhar_lista(clientes)
    st.caption("SofiM · Gestão para quem transforma.")


main()
