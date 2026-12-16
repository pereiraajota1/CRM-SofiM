"""Página de clientes do CRM SofiM: lista com busca, detalhes e cadastro."""
import html
from datetime import date

import streamlit as st

from crm_sofim.models.cliente import Cliente
from crm_sofim.services.auth_service import exigir_login
from crm_sofim.services.sheets_service import SheetsService
from crm_sofim.ui.tema import aplicar_tema

aplicar_tema()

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


def proximo_id(servico: SheetsService) -> str:
    """Gera o próximo código de cliente, por exemplo CLI-005."""
    ids = [int(r["id"].split("-")[1]) for r in servico.listar("clientes")]
    return f"CLI-{max(ids, default=0) + 1:03d}"


def texto_seguro(valor: object) -> str:
    """Escapa o texto para HTML e troca valor vazio por um traço."""
    texto = str(valor).strip() if valor is not None else ""
    return html.escape(texto) if texto else "—"


def so_digitos(valor: object) -> str:
    """Devolve apenas os dígitos de um valor, ignorando pontos e traços."""
    return "".join(c for c in str(valor) if c.isdigit())


def formatar_documento(valor: object) -> str:
    """Formata CPF (11 dígitos) ou CNPJ (14), recolocando o zero que sumiu."""
    digitos = so_digitos(valor)
    if not digitos:
        return "—"
    if len(digitos) <= 11:
        d = digitos.zfill(11)
        return f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}"
    d = digitos.zfill(14)
    return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"


def formatar_cep(valor: object) -> str:
    """Formata o CEP como 00000-000, recolocando o zero que sumiu."""
    digitos = so_digitos(valor)
    if not digitos:
        return "—"
    d = digitos.zfill(8)
    return f"{d[:5]}-{d[5:]}"


def formatar_telefone(valor: object) -> str:
    """Formata telefone ou WhatsApp, por exemplo (73) 98812-3456."""
    digitos = so_digitos(valor)
    if len(digitos) > 11 and digitos.startswith("55"):
        digitos = digitos[2:]
    if len(digitos) == 11:
        return f"({digitos[:2]}) {digitos[2:7]}-{digitos[7:]}"
    if len(digitos) == 10:
        return f"({digitos[:2]}) {digitos[2:6]}-{digitos[6:]}"
    if len(digitos) == 9:
        return f"{digitos[:5]}-{digitos[5:]}"
    if len(digitos) == 8:
        return f"{digitos[:4]}-{digitos[4:]}"
    return texto_seguro(valor)


def formatar_valor(chave: str, valor: object) -> str:
    """Formata um valor para a janela de detalhes conforme o tipo do campo."""
    if chave == "acesso_perfil":
        return "Sim" if str(valor).strip().lower() in ("true", "sim", "1") else "Não"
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
            novo_id = proximo_id(servico)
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
                f"<div class='rotulo-detalhe'>{rotulo}</div>"
                f"<div class='valor-detalhe'>"
                f"{formatar_valor(chave, cliente.get(chave))}</div>",
                unsafe_allow_html=True,
            )


def texto_puro(valor: object) -> str:
    """Devolve o valor como texto simples, sem o 'None' de campos vazios."""
    return "" if valor is None else str(valor).strip()


def digitos_com_zero(valor: object, tamanho: int) -> str:
    """Devolve só os dígitos, recolocando os zeros que sumiram na planilha."""
    digitos = so_digitos(valor)
    return digitos.zfill(tamanho) if digitos else ""


def esta_ativo(cliente: dict) -> bool:
    """Diz se o cliente está ativo; sem valor na planilha conta como ativo."""
    return str(cliente.get("ativo", True)).strip().lower() not in (
        "false", "0", "não", "nao"
    )


@st.dialog("Editar cliente", width="large")
def editar_cliente(cliente: dict) -> None:
    """Abre a janela de edição, já preenchida; id e data de cadastro ficam fixos."""
    id_cliente = cliente.get("id")
    documento = so_digitos(cliente.get("documento"))
    tamanho_doc = 14 if len(documento) > 11 else 11
    with st.form(f"form_edicao_{id_cliente}"):
        fixos = st.columns(3)
        fixos[0].text_input("ID", value=texto_puro(id_cliente), disabled=True)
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
            "Telefone", value=so_digitos(cliente.get("telefone"))
        )
        rua = linha1[2].text_input("Rua", value=texto_puro(cliente.get("rua")))

        linha2 = st.columns(3)
        razao_social = linha2[0].text_input(
            "Razão social", value=texto_puro(cliente.get("razao_social"))
        )
        whatsapp = linha2[1].text_input(
            "WhatsApp", value=so_digitos(cliente.get("whatsapp"))
        )
        cidade = linha2[2].text_input(
            "Cidade", value=texto_puro(cliente.get("cidade"))
        )

        linha3 = st.columns(3)
        documento_novo = linha3[0].text_input(
            "CPF ou CNPJ", value=digitos_com_zero(documento, tamanho_doc)
        )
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
            cadastro = texto_puro(cliente.get("data_cadastro"))
            validado = Cliente(
                id=str(id_cliente),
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
                data_cadastro=date.fromisoformat(cadastro) if cadastro else None,
            )
            obter_servico().atualizar("clientes", id_cliente, validado.to_dict())
            st.session_state["aviso"] = f"Cliente {nome_empresa} atualizado!"
            st.rerun()
        except ValueError as erro:
            st.error(str(erro))


@st.dialog("Excluir cliente")
def confirmar_exclusao(cliente: dict) -> None:
    """Pede para digitar confirmo e, se bater, marca o cliente como inativo."""
    nome = cliente.get("nome_empresa") or "este cliente"
    st.markdown(f"Você vai excluir **{nome}**. Ele some da lista, mas fica na planilha.")
    id_cliente = cliente.get("id")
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
            dados = dict(cliente)
            dados["ativo"] = False
            obter_servico().atualizar("clientes", cliente["id"], dados)
            st.session_state["aviso"] = f"Cliente {nome} excluído."
            st.rerun()
        except ValueError as erro:
            st.error(str(erro))


def filtrar(clientes: list, busca: str) -> list:
    """Mantém só os clientes cujo nome, e-mail ou WhatsApp contém a busca."""
    termo = busca.strip().lower()
    if not termo:
        return clientes
    campos = ("nome_empresa", "email", "whatsapp")
    return [
        c for c in clientes
        if any(termo in str(c.get(campo, "")).lower() for campo in campos)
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
        if st.button("➕ Novo cliente", use_container_width=True):
            novo_cliente()


def desenhar_linha(cliente: dict, indice: int) -> None:
    """Desenha uma linha da lista, com o nome clicável e os ícones com dica."""
    nome, email, whatsapp, acoes = st.columns([1, 1, 1, 0.4])
    if nome.button(
        str(cliente.get("nome_empresa") or "—"),
        key=f"abrir_{indice}",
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
        if icone_editar.button("✏️", key=f"editar_{indice}", help="Editar registro"):
            editar_cliente(cliente)
        if icone_excluir.button("🗑️", key=f"excluir_{indice}", help="Excluir registro"):
            confirmar_exclusao(cliente)


def desenhar_lista(clientes: list) -> None:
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
            st.cache_data.clear()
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
        for indice, cliente in enumerate(encontrados):
            desenhar_linha(cliente, indice)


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
