"""Página de catálogo de serviços do CRM SofiM: custos fixos embutidos."""
import html

import streamlit as st

from crm_sofim.models.servico import Servico
from crm_sofim.services.auth_service import exigir_login
from crm_sofim.services.sheets_service import SheetsService
from crm_sofim.ui.tema import aplicar_tema

aplicar_tema()

CSS_SERVICOS = """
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
.celula-forte { padding: 10px 0; font-size: 15px; color: #1d1d1f; font-weight: 600; }
.celula-nome { padding: 6px 0; font-size: 15px; color: #1d1d1f; font-weight: 600; line-height: 1.2; }
.celula-sub { font-size: 12px; color: #6e6e73; font-weight: 400; }
.vazio { color: #6e6e73; padding: 24px 16px; }
[class*="st-key-editar_srv_"] button, [class*="st-key-excluir_srv_"] button {
    background: transparent; border: none; padding: 4px 8px;
    min-height: 0; border-radius: 8px;
}
[class*="st-key-editar_srv_"] button:hover, [class*="st-key-excluir_srv_"] button:hover {
    background: #e8f1fb;
}
[class*="st-key-atualizar_lista_servicos"] button {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 4px 6px !important;
    min-height: 0 !important;
    color: #6e6e73 !important;
    border-radius: 8px !important;
}
[class*="st-key-atualizar_lista_servicos"] button:hover {
    background: rgba(0, 0, 0, 0.06) !important;
    color: #1d1d1f !important;
}
</style>
"""

UNIDADES_SERVICO = ["serviço", "hora", "dia", "unidade", "km"]


@st.cache_resource
def obter_servico() -> SheetsService:
    """Abre a conexão com a planilha uma vez só e reaproveita."""
    return SheetsService()


def proximo_id(servico: SheetsService) -> str:
    """Gera o próximo código de serviço, por exemplo SRV-001."""
    numeros = []
    for registro in servico.listar("servicos"):
        partes = str(registro.get("id", "")).split("-")
        if len(partes) == 2 and partes[1].isdigit():
            numeros.append(int(partes[1]))
    return f"SRV-{max(numeros, default=0) + 1:03d}"


def texto_seguro(valor: object) -> str:
    texto = str(valor).strip() if valor is not None else ""
    return html.escape(texto) if texto else "—"


def texto_puro(valor: object) -> str:
    return "" if valor is None else str(valor).strip()


def para_numero(valor: object) -> float:
    texto = str(valor).strip().replace("R$", "").replace(" ", "")
    if not texto:
        return 0.0
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    try:
        return float(texto)
    except ValueError:
        return 0.0


def formatar_moeda(valor: float) -> str:
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def esta_ativo(registro: dict) -> bool:
    return str(registro.get("ativo", True)).strip().lower() not in (
        "false", "0", "não", "nao"
    )


@st.dialog("Novo serviço", width="large")
def novo_servico() -> None:
    """Cadastra um serviço padrão com seus custos fixos embutidos."""
    servico_sheets = obter_servico()
    with st.form("form_novo_servico"):
        col1, col2, col3 = st.columns([2, 1, 1])
        nome = col1.text_input("Nome do serviço (aparece ao cliente)", placeholder="Ex.: Gravação de vídeo")
        unidade = col2.selectbox("Unidade", UNIDADES_SERVICO)
        custo_base = col3.number_input("Custo fixo base (R$)", min_value=0.0, value=0.0, step=10.0)

        descricao = st.text_input(
            "Descrição para a proposta (opcional)",
            placeholder="Ex.: Captação em alta definição com edição básica",
        )
        composicao = st.text_input(
            "Composição interna de custos (só você vê)",
            placeholder="Ex.: R$ 65 mão de obra + R$ 15 degradação de equipamento",
        )
        enviado = st.form_submit_button("Salvar serviço")

    if enviado:
        try:
            novo_id = proximo_id(servico_sheets)
            modelo = Servico(
                id=novo_id,
                nome=nome,
                descricao=descricao,
                unidade=unidade,
                custo_base=custo_base,
                composicao_interna=composicao,
                ativo=True,
            )
            servico_sheets.inserir("servicos", modelo.to_dict())
            st.session_state["aviso"] = f"Serviço {nome} ({novo_id}) cadastrado!"
            st.rerun()
        except ValueError as erro:
            st.error(str(erro))


@st.dialog("Editar serviço", width="large")
def editar_servico(registro: dict) -> None:
    """Edita um serviço existente no catálogo."""
    id_srv = texto_puro(registro.get("id"))
    unidade_atual = texto_puro(registro.get("unidade")).lower()
    idx_unidade = UNIDADES_SERVICO.index(unidade_atual) if unidade_atual in UNIDADES_SERVICO else 0

    with st.form(f"form_edit_srv_{id_srv}"):
        col1, col2, col3 = st.columns([2, 1, 1])
        nome = col1.text_input("Nome do serviço", value=texto_puro(registro.get("nome")))
        unidade = col2.selectbox("Unidade", UNIDADES_SERVICO, index=idx_unidade)
        custo_base = col3.number_input(
            "Custo fixo base (R$)",
            min_value=0.0,
            value=para_numero(registro.get("custo_base")),
            step=10.0,
        )

        descricao = st.text_input(
            "Descrição para a proposta (opcional)",
            value=texto_puro(registro.get("descricao")),
        )
        composicao = st.text_input(
            "Composição interna de custos (só você vê)",
            value=texto_puro(registro.get("composicao_interna")),
        )
        enviado = st.form_submit_button("Salvar alterações")

    if enviado:
        try:
            modelo = Servico(
                id=id_srv,
                nome=nome,
                descricao=descricao,
                unidade=unidade,
                custo_base=custo_base,
                composicao_interna=composicao,
                ativo=esta_ativo(registro),
            )
            obter_servico().atualizar("servicos", id_srv, modelo.to_dict())
            st.session_state["aviso"] = f"Serviço {nome} atualizado!"
            st.rerun()
        except ValueError as erro:
            st.error(str(erro))


@st.dialog("Excluir serviço")
def confirmar_exclusao(registro: dict) -> None:
    nome = registro.get("nome") or "este serviço"
    id_srv = texto_puro(registro.get("id"))
    st.markdown(f"Você vai excluir **{nome}**. Ele sai do catálogo, mas permanece na planilha.")
    with st.form(f"form_del_srv_{id_srv}"):
        palavra = st.text_input("Digite confirmo e aperte Enter", key=f"palavra_srv_{id_srv}")
        enviado = st.form_submit_button("Excluir")
    if enviado:
        if palavra.strip().lower() != "confirmo":
            st.error("Digite exatamente: confirmo")
            return
        try:
            dados = dict(registro)
            dados["ativo"] = False
            obter_servico().atualizar("servicos", id_srv, dados)
            st.session_state["aviso"] = f"Serviço {nome} excluído."
            st.rerun()
        except ValueError as erro:
            st.error(str(erro))


def filtrar(servicos: list, busca: str) -> list:
    termo = busca.strip().lower()
    if not termo:
        return servicos
    return [
        s for s in servicos
        if termo in str(s.get("nome", "")).lower()
        or termo in str(s.get("composicao_interna", "")).lower()
        or termo in str(s.get("id", "")).lower()
    ]


def desenhar_cabecalho() -> None:
    esquerda, direita = st.columns([4, 1])
    with esquerda:
        st.markdown(
            "<div class='cabecalho-pagina'><div class='sobretitulo'>"
            "Catálogo</div><h1>Serviços</h1>"
            "<p>Cadastre os serviços padrão e seus custos fixos de execução e equipamento.</p>"
            "</div>",
            unsafe_allow_html=True,
        )
    with direita:
        if st.button("➕ Novo serviço", use_container_width=True):
            novo_servico()


def desenhar_linha(registro: dict, indice: int) -> None:
    nome, composicao, unidade, custo, acoes = st.columns([1.4, 1.5, 0.7, 0.8, 0.4])
    nome.markdown(
        f"<div class='celula-nome'>{texto_seguro(registro.get('nome'))}"
        f"<div class='celula-sub'>{texto_seguro(registro.get('id'))}</div></div>",
        unsafe_allow_html=True,
    )
    composicao.markdown(
        f"<div class='celula'>{texto_seguro(registro.get('composicao_interna'))}</div>",
        unsafe_allow_html=True,
    )
    unidade.markdown(
        f"<div class='celula'>{texto_seguro(registro.get('unidade'))}</div>",
        unsafe_allow_html=True,
    )
    custo.markdown(
        f"<div class='celula-forte'>{formatar_moeda(para_numero(registro.get('custo_base')))}</div>",
        unsafe_allow_html=True,
    )
    with acoes:
        icone_editar, icone_excluir = st.columns(2)
        if icone_editar.button("✏️", key=f"editar_srv_{indice}", help="Editar serviço"):
            editar_servico(registro)
        if icone_excluir.button("🗑️", key=f"excluir_srv_{indice}", help="Excluir serviço"):
            confirmar_exclusao(registro)


def desenhar_lista(servicos: list) -> None:
    with st.container(border=True):
        titulo, btn_atualizar, campo_busca = st.columns(
            [2.7, 0.3, 2], vertical_alignment="center"
        )
        titulo.markdown("**Catálogo de serviços**")
        if btn_atualizar.button(
            "",
            icon=":material/refresh:",
            key="atualizar_lista_servicos",
            help="Atualizar lista",
        ):
            st.cache_data.clear()
            st.rerun()
        busca = campo_busca.text_input(
            "Buscar", placeholder="Buscar serviços", label_visibility="collapsed"
        )
        st.markdown(
            "<div class='cabecalho-tabela'><div>Serviço</div><div>Composição interna</div>"
            "<div>Unidade</div><div>Custo base</div><div></div></div>",
            unsafe_allow_html=True,
        )
        ativos = [s for s in servicos if esta_ativo(s)]
        encontrados = filtrar(ativos, busca)
        if not encontrados:
            st.markdown(
                "<div class='vazio'>Nenhum serviço cadastrado ainda.</div>",
                unsafe_allow_html=True,
            )
        for indice, registro in enumerate(encontrados):
            desenhar_linha(registro, indice)


def main() -> None:
    servico = obter_servico()
    exigir_login(servico)

    st.markdown(CSS_SERVICOS, unsafe_allow_html=True)

    if "aviso" in st.session_state:
        st.success(st.session_state.pop("aviso"))
    servicos = servico.listar("servicos")
    desenhar_cabecalho()
    desenhar_lista(servicos)
    st.caption("SofiM · Gestão para quem transforma.")


main()
