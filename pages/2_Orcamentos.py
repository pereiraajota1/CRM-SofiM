"""Página de orçamentos do CRM SofiM: serviços, custos variáveis, margem final e PDF."""

import html
from datetime import date

import streamlit as st
from fpdf import FPDF

from crm_sofim.models.cliente import Cliente
from crm_sofim.models.item_custo import ItemCusto
from crm_sofim.models.orcamento import Orcamento
from crm_sofim.models.precificacao import ConfigPrecificacao
from crm_sofim.models.servico import Servico, UNIDADES_SERVICO
from crm_sofim.services.auth_service import exigir_login
from crm_sofim.services.sheets_service import SheetsService, limpar_cache
from crm_sofim.ui.tema import aplicar_tema

# ==============================================================================
# Configuração, constantes e CSS
# ==============================================================================

aplicar_tema()

CABECALHO_ORCAMENTOS = [
    "id",
    "cliente_id",
    "descricao",
    "margem_percentual",
    "data_criacao",
    "status",
    "ativo",
    "limite_revisoes",
    "valor_revisao_extra",
    "local_servico",
]

CABECALHO_ITENS = [
    "id",
    "orcamento_id",
    "descricao",
    "categoria",
    "quantidade",
    "unidade",
    "valor_unitario",
    "tipo_item",
]

STATUS_OPCOES = ["Rascunho", "Enviado", "Aprovado", "Recusado", "Contrato gerado"]

COLUNAS_TABELA = [2.1, 1.35, 0.85, 1.0, 1.05, 1.1]
ROTULOS_TABELA = ["Orçamento", "Cliente", "Data", "Valor final", "Status", "Ações"]

CLASSES_STATUS = {
    "rascunho": "status-rascunho",
    "enviado": "status-enviado",
    "aprovado": "status-aprovado",
    "recusado": "status-recusado",
    "contrato gerado": "status-contrato",
}

CSS_ORCAMENTOS = """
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
.celula-codigo { font-size: 12px; color: #6e6e73; font-weight: 400; }
.vazio { color: #6e6e73; padding: 20px 16px; font-size: 14px; }
.etiqueta {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 9999px;
    font-size: 12px;
    font-weight: 500;
    margin-top: 4px;
}
.status-rascunho { background: #f2f2f7; color: #6e6e73; }
.status-enviado  { background: #e8f1fb; color: #0066cc; }
.status-aprovado { background: #e3f4e6; color: #1f7a3a; }
.status-recusado { background: #fdecec; color: #c0392b; }
.status-contrato { background: #efe8fd; color: #5b3cc4; }
.resumo-box {
    background: #f5f5f7;
    border-radius: 14px;
    padding: 14px 18px;
    margin: 12px 0;
}
.resumo-linha {
    display: flex;
    justify-content: space-between;
    font-size: 14px;
    color: #6e6e73;
    padding: 2px 0;
}
.resumo-total {
    display: flex;
    justify-content: space-between;
    font-size: 17px;
    font-weight: 700;
    color: #0b2545;
    border-top: 1px solid #e0e0e0;
    margin-top: 8px;
    padding-top: 8px;
}
[class*="st-key-orc_edit_"] button,
[class*="st-key-orc_pdf_"] button,
[class*="st-key-orc_del_"] button,
[class*="st-key-orc_rest_"] button,
[class*="st-key-rm_"] button,
[class*="st-key-atualizar_orcamentos"] button {
    background: transparent !important;
    border: 1px solid #e0e0e0 !important;
    box-shadow: none !important;
    padding: 6px 8px !important;
    min-height: 0 !important;
    height: auto !important;
    color: #1d1d1f !important;
    border-radius: 10px !important;
}
[class*="st-key-atualizar_orcamentos"] button {
    border: none !important;
    color: #6e6e73 !important;
}
[class*="st-key-orc_edit_"] button p,
[class*="st-key-orc_pdf_"] button p,
[class*="st-key-orc_del_"] button p,
[class*="st-key-orc_rest_"] button p,
[class*="st-key-rm_"] button p,
[class*="st-key-orc_edit_"] button span,
[class*="st-key-orc_pdf_"] button span,
[class*="st-key-orc_del_"] button span,
[class*="st-key-orc_rest_"] button span,
[class*="st-key-rm_"] button span,
[class*="st-key-atualizar_orcamentos"] button span {
    color: #1d1d1f !important;
    font-size: 16px !important;
}
[class*="st-key-orc_edit_"] button:hover,
[class*="st-key-orc_pdf_"] button:hover,
[class*="st-key-orc_rest_"] button:hover,
[class*="st-key-atualizar_orcamentos"] button:hover {
    background: #f5f5f7 !important;
}
[class*="st-key-orc_del_"] button:hover,
[class*="st-key-rm_"] button:hover {
    background: #fdecec !important;
    border-color: #f5c2be !important;
}
[class*="st-key-orc_del_"] button:hover span,
[class*="st-key-rm_"] button:hover span {
    color: #c0392b !important;
}
[data-testid="stDownloadButton"] > button {
    border-radius: 9999px;
}
</style>
"""


# ==============================================================================
# Utilitários de formatação e cálculo
# ==============================================================================


@st.cache_resource
def obter_servico() -> SheetsService:
    """Abre a conexão com a planilha uma única vez e reaproveita."""
    return SheetsService()


def texto_seguro(valor: object) -> str:
    return html.escape(str(valor if valor is not None else "").strip())


def formatar_moeda(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_data(valor: object) -> str:
    texto = str(valor if valor is not None else "").strip()[:10]
    try:
        return date.fromisoformat(texto).strftime("%d/%m/%Y")
    except ValueError:
        return texto or "—"


def para_data_obj(valor: object) -> date:
    texto = str(valor if valor is not None else "").strip()[:10]
    try:
        return date.fromisoformat(texto)
    except ValueError:
        return date.today()


def itens_do_orcamento(orcamento_id: str, itens: list[ItemCusto]) -> list[ItemCusto]:
    return [item for item in itens if item.orcamento_id == orcamento_id]


def calcular_totais(
    itens_orc: list[ItemCusto], margem_percentual: float
) -> tuple[float, float, float, float]:
    """Devolve (custo_servicos, custo_variaveis, custo_total, valor_final)."""
    custo_servicos = sum(
        i.quantidade * i.valor_unitario for i in itens_orc if not i.eh_custo_variavel
    )
    custo_variaveis = sum(
        i.quantidade * i.valor_unitario for i in itens_orc if i.eh_custo_variavel
    )
    custo_total = custo_servicos + custo_variaveis
    valor_final = custo_total * (1 + margem_percentual / 100)
    return custo_servicos, custo_variaveis, custo_total, valor_final


def proximo_id(registros: list[dict], prefixo: str) -> str:
    alvo = f"{prefixo.upper()}-"
    numeros = []
    for r in registros:
        codigo = str(r.get("id", "")).strip()
        if codigo.upper().startswith(alvo):
            sufixo = codigo[len(alvo):]
            if sufixo.isdigit():
                numeros.append(int(sufixo))
    return f"{prefixo.upper()}-{max(numeros, default=0) + 1:03d}"


def html_etiqueta_status(status: str) -> str:
    classe = CLASSES_STATUS.get(status.strip().lower(), "status-rascunho")
    return f"<span class='etiqueta {classe}'>{texto_seguro(status)}</span>"


# ==============================================================================
# Leitura e persistência na planilha
# ==============================================================================


def garantir_tabelas(servico: SheetsService) -> None:
    if not st.session_state.get("tabelas_orcamentos_prontas"):
        servico.garantir_tabela("orcamentos", CABECALHO_ORCAMENTOS)
        servico.garantir_tabela("itens_custo", CABECALHO_ITENS)
        st.session_state["tabelas_orcamentos_prontas"] = True


def carregar_clientes(servico: SheetsService) -> list[Cliente]:
    resultado: list[Cliente] = []
    for r in servico.listar("clientes"):
        if not str(r.get("id", "")).strip():
            continue
        try:
            resultado.append(Cliente.from_dict(r))
        except ValueError:
            continue
    return resultado


def carregar_servicos(servico: SheetsService) -> list[Servico]:
    resultado: list[Servico] = []
    for r in servico.listar("servicos"):
        if not str(r.get("id", "")).strip():
            continue
        try:
            resultado.append(Servico.from_dict(r))
        except ValueError:
            continue
    return resultado


def carregar_config_precificacao(servico: SheetsService) -> ConfigPrecificacao | None:
    try:
        linhas = servico.listar("config_precificacao")
    except Exception:
        return None
    if not linhas:
        return None
    try:
        return ConfigPrecificacao.from_dict(linhas[0])
    except ValueError:
        return None


def carregar_orcamentos(servico: SheetsService) -> list[Orcamento]:
    resultado: list[Orcamento] = []
    for r in servico.listar("orcamentos"):
        if not str(r.get("id", "")).strip():
            continue
        try:
            resultado.append(Orcamento.from_dict(r))
        except ValueError:
            continue
    return resultado


def carregar_itens(servico: SheetsService) -> list[ItemCusto]:
    resultado: list[ItemCusto] = []
    for r in servico.listar("itens_custo"):
        if not str(r.get("id", "")).strip():
            continue
        try:
            resultado.append(ItemCusto.from_dict(r))
        except ValueError:
            continue
    return resultado


# ==============================================================================
# Geração de PDF (padrão SofiM com suporte a 0 revisões)
# ==============================================================================


def texto_pdf(valor: object) -> str:
    texto = str(valor).strip() if valor is not None else ""
    substituicoes = {
        "—": "-",
        "–": "-",
        "•": "-",
        "“": '"',
        "”": '"',
        "’": "'",
        "‘": "'",
        "\u00a0": " ",
    }
    for antigo, novo in substituicoes.items():
        texto = texto.replace(antigo, novo)
    return texto.encode("latin-1", "replace").decode("latin-1")


def gerar_pdf_orcamento(
    orcamento: Orcamento, itens: list[ItemCusto], nome_cliente: str
) -> bytes:
    itens_orc = itens_do_orcamento(orcamento.id, itens)
    servicos_orc = [i for i in itens_orc if not i.eh_custo_variavel]
    custo_servicos, _, _, total_final = calcular_totais(
        itens_orc, orcamento.margem_percentual
    )
    fator_diluicao = (total_final / custo_servicos) if custo_servicos > 0 else 1.0

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 22)
    pdf.set_text_color(11, 37, 69)
    pdf.cell(0, 10, "SofiM", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(110, 110, 115)
    pdf.cell(
        0, 6, texto_pdf("Gestão para quem transforma."), new_x="LMARGIN", new_y="NEXT"
    )
    pdf.ln(6)

    pdf.set_font("Helvetica", "B", 16)
    pdf.set_text_color(29, 29, 31)
    pdf.cell(
        0,
        9,
        texto_pdf(f"Proposta Comercial · {orcamento.id}"),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(2)

    dados = [
        ("Projeto", orcamento.descricao),
        ("Cliente", nome_cliente),
        ("Local", orcamento.local_servico or "A definir"),
        ("Data", formatar_data(orcamento.data_criacao)),
    ]
    for rotulo, valor in dados:
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(110, 110, 115)
        pdf.cell(35, 7, texto_pdf(rotulo))
        pdf.set_font("Helvetica", "", 11)
        pdf.set_text_color(29, 29, 31)
        pdf.cell(0, 7, texto_pdf(valor), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)

    larguras = (88, 26, 28, 48)
    cabecalhos = ("Serviço", "Qtd", "Unid.", "Investimento")
    pdf.set_fill_color(245, 245, 247)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(110, 110, 115)
    for largura, titulo in zip(larguras, cabecalhos):
        alinha = "R" if titulo == "Investimento" else "L"
        pdf.cell(largura, 9, texto_pdf(titulo), fill=True, align=alinha)
    pdf.ln()

    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(29, 29, 31)
    for item in servicos_orc:
        valor_cliente_item = (item.quantidade * item.valor_unitario) * fator_diluicao
        pdf.cell(larguras[0], 8, texto_pdf(item.descricao)[:46])
        pdf.cell(larguras[1], 8, f"{item.quantidade:g}")
        pdf.cell(larguras[2], 8, texto_pdf(item.unidade)[:12])
        pdf.cell(larguras[3], 8, formatar_moeda(valor_cliente_item), align="R")
        pdf.ln()

    if not servicos_orc:
        pdf.cell(0, 8, texto_pdf("Nenhum serviço listado nesta proposta."))
        pdf.ln()

    pdf.ln(4)
    largura_rotulo = sum(larguras[:3])
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(11, 37, 69)
    pdf.cell(largura_rotulo, 10, "Investimento Total", align="R")
    pdf.cell(larguras[3], 10, formatar_moeda(total_final), align="R")
    pdf.ln(12)

    limite_rev = int(orcamento.limite_revisoes)
    valor_extra = float(orcamento.valor_revisao_extra)
    pdf.set_fill_color(245, 245, 247)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(29, 29, 31)
    pdf.cell(
        0,
        8,
        texto_pdf("Condições de Revisão e Alterações"),
        fill=True,
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(110, 110, 115)
    if limite_rev == 0:
        texto_rev = (
            "Este orçamento não contempla rodadas de alterações/revisões sem custo adicional. "
            f"Cada solicitação de alteração terá o valor adicional de "
            f"{formatar_moeda(valor_extra)} por revisão."
        )
    else:
        texto_rev = (
            f"Este orçamento contempla até {limite_rev} rodada(s) de alterações/revisões sem custo adicional. "
            f"A partir da {limite_rev + 1}ª solicitação de alteração, será cobrado o valor adicional de "
            f"{formatar_moeda(valor_extra)} por revisão extra."
        )
    pdf.multi_cell(0, 6, texto_pdf(texto_rev))
    return bytes(pdf.output())


# ==============================================================================
# Estado dinâmico e modal de criação / edição
# ==============================================================================


def _limpar_prefixo(prefixo: str) -> None:
    chaves = [k for k in st.session_state if k.startswith(f"{prefixo}_")]
    for chave in chaves:
        st.session_state.pop(chave, None)


def _registrar_linha(
    prefixo: str,
    tag: str,
    descricao: str,
    categoria: str,
    quantidade: float,
    unidade: str,
    valor_unitario: float,
) -> dict:
    seq = st.session_state.get(f"{prefixo}_seq", 0) + 1
    st.session_state[f"{prefixo}_seq"] = seq
    rid = str(seq)

    unid_norm = str(unidade or "").strip() or "serviço"
    st.session_state[f"{prefixo}_{tag}_desc_{rid}"] = str(descricao or "")
    st.session_state[f"{prefixo}_{tag}_qtd_{rid}"] = float(quantidade)
    st.session_state[f"{prefixo}_{tag}_unid_{rid}"] = unid_norm
    st.session_state[f"{prefixo}_{tag}_val_{rid}"] = float(valor_unitario)
    return {"rid": rid, "categoria": str(categoria or "").strip() or "serviço"}


def preparar_estado_modal(
    prefixo: str,
    orcamento: Orcamento | None,
    itens_orc: list[ItemCusto],
    clientes_ativos: list[Cliente],
) -> None:
    _limpar_prefixo(prefixo)
    st.session_state[f"{prefixo}_seq"] = 0
    st.session_state[f"{prefixo}_servicos"] = []
    st.session_state[f"{prefixo}_variaveis"] = []

    if orcamento is None:
        st.session_state[f"{prefixo}_desc"] = ""
        st.session_state[f"{prefixo}_cliente"] = (
            clientes_ativos[0].id if clientes_ativos else ""
        )
        st.session_state[f"{prefixo}_local"] = ""
        st.session_state[f"{prefixo}_data"] = date.today()
        st.session_state[f"{prefixo}_status"] = "Rascunho"
        st.session_state[f"{prefixo}_margem"] = 20.0
        st.session_state[f"{prefixo}_rev_lim"] = 3
        st.session_state[f"{prefixo}_rev_val"] = 0.0
    else:
        st.session_state[f"{prefixo}_desc"] = orcamento.descricao
        st.session_state[f"{prefixo}_cliente"] = orcamento.cliente_id
        st.session_state[f"{prefixo}_local"] = orcamento.local_servico
        st.session_state[f"{prefixo}_data"] = para_data_obj(orcamento.data_criacao)
        st.session_state[f"{prefixo}_status"] = orcamento.status
        st.session_state[f"{prefixo}_margem"] = float(orcamento.margem_percentual)
        st.session_state[f"{prefixo}_rev_lim"] = int(orcamento.limite_revisoes)
        st.session_state[f"{prefixo}_rev_val"] = float(orcamento.valor_revisao_extra)

        for item in itens_orc:
            if item.eh_custo_variavel:
                linha = _registrar_linha(
                    prefixo,
                    "v",
                    item.descricao,
                    item.categoria,
                    item.quantidade,
                    item.unidade,
                    item.valor_unitario,
                )
                st.session_state[f"{prefixo}_variaveis"].append(linha)
            else:
                linha = _registrar_linha(
                    prefixo,
                    "s",
                    item.descricao,
                    item.categoria,
                    item.quantidade,
                    item.unidade,
                    item.valor_unitario,
                )
                st.session_state[f"{prefixo}_servicos"].append(linha)


def _cb_add_servico_catalogo(
    prefixo: str,
    mapa_servicos: dict[str, Servico],
    config: ConfigPrecificacao | None,
) -> None:
    srv_id = st.session_state.get(f"{prefixo}_cat_sel")
    srv = mapa_servicos.get(srv_id) if srv_id else None
    if not srv:
        return
    linha = _registrar_linha(
        prefixo,
        "s",
        srv.nome,
        srv.tipo,
        1.0,
        srv.unidade,
        srv.custo_unitario(config),
    )
    st.session_state[f"{prefixo}_servicos"].append(linha)


def _cb_add_linha(
    prefixo: str, tag: str, chave_lista: str, categoria: str, unidade: str
) -> None:
    linha = _registrar_linha(prefixo, tag, "", categoria, 1.0, unidade, 0.0)
    st.session_state[f"{prefixo}_{chave_lista}"].append(linha)


def _cb_remover_linha(prefixo: str, tag: str, chave_lista: str, rid: str) -> None:
    lista = st.session_state.get(f"{prefixo}_{chave_lista}", [])
    st.session_state[f"{prefixo}_{chave_lista}"] = [
        item for item in lista if item["rid"] != rid
    ]
    for campo in ("desc", "qtd", "unid", "val"):
        st.session_state.pop(f"{prefixo}_{tag}_{campo}_{rid}", None)


def _renderizar_linhas_itens(
    prefixo: str, tag: str, chave_lista: str, placeholder: str
) -> list[dict]:
    lista = st.session_state.get(f"{prefixo}_{chave_lista}", [])
    if not lista:
        st.caption("Nenhum item adicionado ainda.")
        return []

    hdr = st.columns([2.8, 0.9, 1.1, 1.2, 0.45])
    hdr[0].caption("Descrição")
    hdr[1].caption("Qtd")
    hdr[2].caption("Unid.")
    hdr[3].caption("Valor unit. (R$)")
    hdr[4].caption("")

    coletados = []
    for item in lista:
        rid = item["rid"]
        unid_salva = str(
            st.session_state.get(f"{prefixo}_{tag}_unid_{rid}", "serviço")
        ).strip()
        opcoes_unid = list(UNIDADES_SERVICO)
        if unid_salva and unid_salva not in opcoes_unid:
            opcoes_unid.append(unid_salva)

        c = st.columns([2.8, 0.9, 1.1, 1.2, 0.45], vertical_alignment="center")
        desc = c[0].text_input(
            "Descrição",
            key=f"{prefixo}_{tag}_desc_{rid}",
            label_visibility="collapsed",
            placeholder=placeholder,
        )
        qtd = c[1].number_input(
            "Qtd",
            min_value=0.0,
            step=1.0,
            format="%.2f",
            key=f"{prefixo}_{tag}_qtd_{rid}",
            label_visibility="collapsed",
        )
        unid = c[2].selectbox(
            "Unidade",
            options=opcoes_unid,
            key=f"{prefixo}_{tag}_unid_{rid}",
            label_visibility="collapsed",
        )
        val = c[3].number_input(
            "Valor unitário",
            min_value=0.0,
            step=10.0,
            format="%.2f",
            key=f"{prefixo}_{tag}_val_{rid}",
            label_visibility="collapsed",
        )
        c[4].button(
            "",
            icon=":material/close:",
            key=f"rm_{prefixo}_{tag}_{rid}",
            help="Remover item",
            on_click=_cb_remover_linha,
            args=(prefixo, tag, chave_lista, rid),
        )
        coletados.append(
            {
                "descricao": desc or "",
                "categoria": item["categoria"],
                "quantidade": float(qtd or 0.0),
                "unidade": unid,
                "valor_unitario": float(val or 0.0),
                "tipo_item": "servico" if tag == "s" else "custo_variavel",
            }
        )
    return coletados


@st.dialog("Orçamento", width="large")
def abrir_modal_orcamento(
    servico: SheetsService,
    clientes: list[Cliente],
    servicos_catalogo: list[Servico],
    config: ConfigPrecificacao | None,
    orcamento_edicao: Orcamento | None,
) -> None:
    eh_edicao = orcamento_edicao is not None
    prefixo = "orc_edit" if eh_edicao else "orc_novo"

    st.subheader(
        f"Editar orçamento · {orcamento_edicao.id}"
        if eh_edicao
        else "Novo orçamento"
    )

    mapa_clientes = {c.id: c.nome_empresa for c in clientes}
    opcoes_clientes = [c.id for c in clientes if c.ativo]
    cliente_salvo = st.session_state.get(f"{prefixo}_cliente", "")
    if cliente_salvo and cliente_salvo not in opcoes_clientes:
        opcoes_clientes.append(cliente_salvo)

    if not opcoes_clientes:
        st.warning("Cadastre pelo menos um cliente ativo antes de criar um orçamento.")
        return

    status_salvo = st.session_state.get(f"{prefixo}_status", "Rascunho")
    opcoes_status = list(STATUS_OPCOES)
    if status_salvo not in opcoes_status:
        opcoes_status.append(status_salvo)

    # Dados principais
    linha1 = st.columns([2.2, 1.4])
    descricao = linha1[0].text_input(
        "Descrição / Projeto *",
        key=f"{prefixo}_desc",
        placeholder="Ex.: Gestão mensal de redes sociais",
    )
    cliente_id = linha1[1].selectbox(
        "Cliente *",
        options=opcoes_clientes,
        format_func=lambda cid: f"{mapa_clientes.get(cid, cid)} ({cid})",
        key=f"{prefixo}_cliente",
    )

    linha2 = st.columns([1.6, 1.0, 1.0])
    local_servico = linha2[0].text_input(
        "Local do serviço",
        key=f"{prefixo}_local",
        placeholder="Ex.: Remoto / Ilhéus - BA",
    )
    data_criacao = linha2[1].date_input(
        "Data",
        format="DD/MM/YYYY",
        key=f"{prefixo}_data",
    )
    status = linha2[2].selectbox(
        "Status",
        options=opcoes_status,
        key=f"{prefixo}_status",
    )

    linha3 = st.columns([1.0, 1.0, 1.0])
    limite_revisoes = linha3[0].number_input(
        "Limite de revisões",
        min_value=0,
        step=1,
        key=f"{prefixo}_rev_lim",
    )
    valor_revisao_extra = linha3[1].number_input(
        "Valor revisão extra (R$)",
        min_value=0.0,
        step=10.0,
        format="%.2f",
        key=f"{prefixo}_rev_val",
    )
    margem_percentual = linha3[2].number_input(
        "Margem final (%)",
        min_value=0.0,
        step=1.0,
        format="%.2f",
        key=f"{prefixo}_margem",
    )

    margem_num = float(margem_percentual or 0.0)
    rev_lim_num = int(limite_revisoes or 0)
    rev_val_num = float(valor_revisao_extra or 0.0)
    data_iso = (data_criacao or date.today()).isoformat()

    st.markdown("---")
    st.markdown("**Serviços**")

    servicos_ativos = [s for s in servicos_catalogo if s.ativo]
    mapa_servicos = {s.id: s for s in servicos_ativos}
    if servicos_ativos:
        barra_cat = st.columns([2.4, 1.1, 1.0], vertical_alignment="bottom")
        barra_cat[0].selectbox(
            "Importar do catálogo de serviços",
            options=list(mapa_servicos.keys()),
            format_func=lambda sid: (
                f"{mapa_servicos[sid].nome} — "
                f"{formatar_moeda(mapa_servicos[sid].custo_unitario(config))}"
            ),
            key=f"{prefixo}_cat_sel",
        )
        barra_cat[1].button(
            "Adicionar serviço",
            use_container_width=True,
            key=f"{prefixo}_add_cat",
            on_click=_cb_add_servico_catalogo,
            args=(prefixo, mapa_servicos, config),
        )
        barra_cat[2].button(
            "+ Manual",
            use_container_width=True,
            key=f"{prefixo}_add_srv",
            on_click=_cb_add_linha,
            args=(prefixo, "s", "servicos", "serviço", "serviço"),
        )
    else:
        st.button(
            "+ Adicionar serviço manual",
            key=f"{prefixo}_add_srv",
            on_click=_cb_add_linha,
            args=(prefixo, "s", "servicos", "serviço", "serviço"),
        )

    servicos_coletados = _renderizar_linhas_itens(
        prefixo, "s", "servicos", "Ex.: Edição de vídeos"
    )

    st.markdown("**Custos variáveis (internos — diluídos no PDF do cliente)**")
    st.button(
        "+ Adicionar custo variável",
        key=f"{prefixo}_add_var",
        on_click=_cb_add_linha,
        args=(prefixo, "v", "variaveis", "custo variável", "unidade"),
    )
    variaveis_coletadas = _renderizar_linhas_itens(
        prefixo, "v", "variaveis", "Ex.: Deslocamento / freela / impressão"
    )

    # Resumo em tempo real
    custo_serv = sum(
        i["quantidade"] * i["valor_unitario"]
        for i in servicos_coletados
        if i["descricao"].strip()
    )
    custo_var = sum(
        i["quantidade"] * i["valor_unitario"]
        for i in variaveis_coletadas
        if i["descricao"].strip()
    )
    custo_total = custo_serv + custo_var
    valor_final = custo_total * (1 + margem_num / 100)

    st.markdown(
        "<div class='resumo-box'>"
        f"<div class='resumo-linha'><span>Subtotal serviços</span><span>{formatar_moeda(custo_serv)}</span></div>"
        f"<div class='resumo-linha'><span>Subtotal custos variáveis</span><span>{formatar_moeda(custo_var)}</span></div>"
        f"<div class='resumo-linha'><span>Custo base total</span><span>{formatar_moeda(custo_total)}</span></div>"
        f"<div class='resumo-linha'><span>Margem ({margem_num:.2f}%)</span><span>{formatar_moeda(valor_final - custo_total)}</span></div>"
        f"<div class='resumo-total'><span>Investimento final ao cliente</span><span>{formatar_moeda(valor_final)}</span></div>"
        "</div>",
        unsafe_allow_html=True,
    )

    acoes = st.columns([1.2, 1.0])
    salvar = acoes[0].button(
        "Salvar alterações" if eh_edicao else "Criar orçamento",
        type="primary",
        use_container_width=True,
        key=f"{prefixo}_salvar",
    )

    if eh_edicao:
        try:
            itens_preview = [
                ItemCusto(
                    id=f"TMP-{idx}",
                    orcamento_id=orcamento_edicao.id,
                    descricao=i["descricao"].strip(),
                    categoria=i["categoria"],
                    quantidade=i["quantidade"],
                    unidade=i["unidade"],
                    valor_unitario=i["valor_unitario"],
                    tipo_item=i["tipo_item"],
                )
                for idx, i in enumerate(
                    servicos_coletados + variaveis_coletadas, start=1
                )
                if i["descricao"].strip()
            ]
            orc_preview = Orcamento(
                id=orcamento_edicao.id,
                cliente_id=cliente_id,
                descricao=(descricao or "").strip() or orcamento_edicao.descricao,
                margem_percentual=margem_num,
                data_criacao=data_iso,
                status=status,
                ativo=orcamento_edicao.ativo,
                limite_revisoes=rev_lim_num,
                valor_revisao_extra=rev_val_num,
                local_servico=(local_servico or "").strip(),
            )
            pdf_bytes = gerar_pdf_orcamento(
                orc_preview, itens_preview, mapa_clientes.get(cliente_id, cliente_id)
            )
            acoes[1].download_button(
                "Baixar PDF",
                data=pdf_bytes,
                file_name=f"{orcamento_edicao.id}_Orcamento.pdf",
                mime="application/pdf",
                use_container_width=True,
                key=f"{prefixo}_baixar_pdf",
            )
        except ValueError as erro:
            acoes[1].caption(str(erro))

    if salvar:
        try:
            limpar_cache()
            orc_id = (
                orcamento_edicao.id
                if eh_edicao
                else proximo_id(servico.listar("orcamentos"), "ORC")
            )
            novo_orc = Orcamento(
                id=orc_id,
                cliente_id=cliente_id,
                descricao=descricao or "",
                margem_percentual=margem_num,
                data_criacao=data_iso,
                status=status,
                ativo=orcamento_edicao.ativo if eh_edicao else True,
                limite_revisoes=rev_lim_num,
                valor_revisao_extra=rev_val_num,
                local_servico=local_servico or "",
            )

            todos_brutos = servicos_coletados + variaveis_coletadas
            itens_validos_brutos = [i for i in todos_brutos if i["descricao"].strip()]

            linhas_itens_atuais = servico.listar("itens_custo")
            prox_num = 1
            for r in linhas_itens_atuais:
                codigo = str(r.get("id", "")).strip()
                if codigo.upper().startswith("ITC-") and codigo[4:].isdigit():
                    prox_num = max(prox_num, int(codigo[4:]) + 1)

            novos_itens = [
                ItemCusto(
                    id=f"ITC-{prox_num + idx:03d}",
                    orcamento_id=orc_id,
                    descricao=i["descricao"],
                    categoria=i["categoria"],
                    quantidade=i["quantidade"],
                    unidade=i["unidade"],
                    valor_unitario=i["valor_unitario"],
                    tipo_item=i["tipo_item"],
                )
                for idx, i in enumerate(itens_validos_brutos)
            ]

            with st.spinner("Salvando orçamento na planilha..."):
                if eh_edicao:
                    servico.atualizar("orcamentos", orc_id, novo_orc.to_dict())
                    ids_antigos = [
                        str(r.get("id", "")).strip()
                        for r in linhas_itens_atuais
                        if str(r.get("orcamento_id", "")).strip() == orc_id
                        and str(r.get("id", "")).strip()
                    ]
                    for item_id in ids_antigos:
                        servico.excluir("itens_custo", item_id)
                else:
                    servico.inserir("orcamentos", novo_orc.to_dict())

                if novos_itens:
                    servico.inserir_varios(
                        "itens_custo", [item.to_dict() for item in novos_itens]
                    )

            _limpar_prefixo(prefixo)
            st.session_state["orc_flash"] = (
                f"Orçamento {orc_id} atualizado com sucesso."
                if eh_edicao
                else f"Orçamento {orc_id} criado com sucesso."
            )
            st.rerun()
        except ValueError as erro:
            st.error(str(erro))
        except Exception as erro:
            st.error(f"Não foi possível salvar o orçamento: {erro}")


@st.dialog("PDF do Orçamento")
def abrir_modal_pdf(
    orcamento: Orcamento, itens: list[ItemCusto], nome_cliente: str
) -> None:
    st.markdown(f"**{orcamento.descricao}** ({orcamento.id})")
    st.caption(
        f"Cliente: {nome_cliente} · Revisões incluídas: {int(orcamento.limite_revisoes)}"
    )
    pdf_bytes = gerar_pdf_orcamento(orcamento, itens, nome_cliente)
    st.download_button(
        "Baixar PDF da proposta",
        data=pdf_bytes,
        file_name=f"{orcamento.id}_Orcamento.pdf",
        mime="application/pdf",
        type="primary",
        use_container_width=True,
        key=f"dl_modal_{orcamento.id}",
    )


# ==============================================================================
# Página principal
# ==============================================================================


def main() -> None:
    servico = obter_servico()
    exigir_login(servico)
    garantir_tabelas(servico)

    st.markdown(CSS_ORCAMENTOS, unsafe_allow_html=True)

    mensagem = st.session_state.pop("orc_flash", None)
    if mensagem:
        st.success(mensagem)

    clientes = carregar_clientes(servico)
    servicos_catalogo = carregar_servicos(servico)
    config = carregar_config_precificacao(servico)
    orcamentos = carregar_orcamentos(servico)
    itens = carregar_itens(servico)

    mapa_clientes = {c.id: c.nome_empresa for c in clientes}

    topo = st.columns([2.85, 0.3, 1.0], vertical_alignment="bottom")
    topo[0].markdown(
        "<div class='cabecalho-pagina'>"
        "<div class='sobretitulo'>Comercial</div>"
        "<h1>Orçamentos</h1>"
        "<p>Monte propostas com serviços do catálogo, custos variáveis internos, margem final e geração de PDF.</p>"
        "</div>",
        unsafe_allow_html=True,
    )
    if topo[1].button(
        "",
        icon=":material/refresh:",
        key="atualizar_orcamentos",
        help="Atualizar dados da planilha",
    ):
        limpar_cache()
        st.rerun()
    if topo[2].button("+ Novo orçamento", type="primary", use_container_width=True):
        preparar_estado_modal("orc_novo", None, [], [c for c in clientes if c.ativo])
        abrir_modal_orcamento(servico, clientes, servicos_catalogo, config, None)

    ativos = [o for o in orcamentos if o.ativo]
    em_aberto = [o for o in ativos if o.status.lower() in ("rascunho", "enviado")]
    aprovados = [o for o in ativos if o.status.lower() == "aprovado"]
    valor_aprovados = sum(
        calcular_totais(itens_do_orcamento(o.id, itens), o.margem_percentual)[3]
        for o in aprovados
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Orçamentos ativos", len(ativos))
    m2.metric("Rascunho / Enviado", len(em_aberto))
    m3.metric("Aprovados", len(aprovados))
    m4.metric("Total aprovado", formatar_moeda(valor_aprovados))

    st.markdown("")
    filtros = st.columns([2.4, 1.2, 1.0], vertical_alignment="bottom")
    busca = (
        filtros[0]
        .text_input(
            "Buscar",
            placeholder="Código, descrição, cliente ou local...",
        )
        .strip()
        .lower()
    )
    filtro_status = filtros[1].selectbox(
        "Status",
        options=["Todos"] + STATUS_OPCOES,
    )
    mostrar_arquivados = filtros[2].checkbox("Mostrar arquivados", value=False)

    lista_filtrada = []
    for orc in sorted(orcamentos, key=lambda o: (o.data_criacao, o.id), reverse=True):
        if not mostrar_arquivados and not orc.ativo:
            continue
        if filtro_status != "Todos" and orc.status != filtro_status:
            continue
        nome_cli = mapa_clientes.get(orc.cliente_id, orc.cliente_id)
        if busca and not (
            busca in orc.id.lower()
            or busca in orc.descricao.lower()
            or busca in nome_cli.lower()
            or busca in orc.local_servico.lower()
        ):
            continue
        lista_filtrada.append(orc)

    cabecalho_html = "".join(
        f"<div style='flex:{peso};'>{rotulo}</div>"
        for peso, rotulo in zip(COLUNAS_TABELA, ROTULOS_TABELA)
    )
    st.markdown(
        f"<div class='cabecalho-tabela'>{cabecalho_html}</div>",
        unsafe_allow_html=True,
    )

    if not lista_filtrada:
        st.markdown(
            "<div class='vazio'>Nenhum orçamento encontrado com os filtros atuais.</div>",
            unsafe_allow_html=True,
        )
        st.caption("SofiM · Gestão para quem transforma.")
        return

    for idx, orc in enumerate(lista_filtrada):
        nome_cli = mapa_clientes.get(orc.cliente_id, orc.cliente_id)
        itens_orc = itens_do_orcamento(orc.id, itens)
        _, _, _, total_final = calcular_totais(itens_orc, orc.margem_percentual)

        colunas = st.columns(COLUNAS_TABELA, vertical_alignment="center")
        sufixo_arq = " · Arquivado" if not orc.ativo else ""
        sub_local = f" · {texto_seguro(orc.local_servico)}" if orc.local_servico else ""
        colunas[0].markdown(
            f"<div class='celula-nome'>{texto_seguro(orc.descricao)}"
            f"<div class='celula-codigo'>{texto_seguro(orc.id)}{sub_local}{sufixo_arq}</div>"
            "</div>",
            unsafe_allow_html=True,
        )
        colunas[1].markdown(
            f"<div class='celula'>{texto_seguro(nome_cli)}</div>",
            unsafe_allow_html=True,
        )
        colunas[2].markdown(
            f"<div class='celula'>{formatar_data(orc.data_criacao)}</div>",
            unsafe_allow_html=True,
        )
        colunas[3].markdown(
            f"<div class='celula-forte'>{formatar_moeda(total_final)}</div>",
            unsafe_allow_html=True,
        )
        colunas[4].markdown(html_etiqueta_status(orc.status), unsafe_allow_html=True)

        b1, b2, b3 = colunas[5].columns(3)
        if b1.button(
            "",
            icon=":material/edit:",
            key=f"orc_edit_{orc.id}_{idx}",
            help="Editar",
        ):
            preparar_estado_modal("orc_edit", orc, itens_orc, clientes)
            abrir_modal_orcamento(servico, clientes, servicos_catalogo, config, orc)

        if b2.button(
            "",
            icon=":material/picture_as_pdf:",
            key=f"orc_pdf_{orc.id}_{idx}",
            help="Gerar PDF",
        ):
            abrir_modal_pdf(orc, itens_orc, nome_cli)

        if orc.ativo:
            if b3.button(
                "",
                icon=":material/archive:",
                key=f"orc_del_{orc.id}_{idx}",
                help="Arquivar",
            ):
                try:
                    servico.atualizar("orcamentos", orc.id, {"ativo": False})
                    st.session_state["orc_flash"] = f"Orçamento {orc.id} arquivado."
                    st.rerun()
                except Exception as erro:
                    st.error(f"Não foi possível arquivar: {erro}")
        else:
            if b3.button(
                "",
                icon=":material/unarchive:",
                key=f"orc_rest_{orc.id}_{idx}",
                help="Restaurar",
            ):
                try:
                    servico.atualizar("orcamentos", orc.id, {"ativo": True})
                    st.session_state["orc_flash"] = f"Orçamento {orc.id} restaurado."
                    st.rerun()
                except Exception as erro:
                    st.error(f"Não foi possível restaurar: {erro}")

        st.markdown(
            "<hr style='margin:0; border:none; border-top:1px solid #e0e0e0;'>",
            unsafe_allow_html=True,
        )

    st.caption("SofiM · Gestão para quem transforma.")


main()
