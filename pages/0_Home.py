"""Página inicial do CRM SofiM conectada aos dados reais da planilha."""
import html
from datetime import date

import pandas as pd
import streamlit as st

from crm_sofim.models.cliente import Cliente
from crm_sofim.models.contrato import Contrato
from crm_sofim.models.item_custo import ItemCusto
from crm_sofim.models.orcamento import Orcamento
from crm_sofim.models.servico import Servico
from crm_sofim.services.auth_service import eh_admin, exigir_login
from crm_sofim.services.sheets_service import SheetsService, limpar_cache
from crm_sofim.ui.tema import aplicar_tema

# ==============================================================================
# Configuração, constantes e CSS
# ==============================================================================

aplicar_tema()

CLASSES_STATUS = {
    "aprovado": "st-aprovado",
    "enviado": "st-enviado",
    "rascunho": "st-rascunho",
    "recusado": "st-recusado",
    "contrato gerado": "st-contrato",
}

CSS_HOME = """
<style>
.block-container { max-width: 100%; padding: 4rem 3rem 2rem 3rem; }
[data-testid="stSidebar"] { max-width: 260px; }
.topo {
    display: flex; justify-content: space-between; align-items: center;
    margin-bottom: 16px; color: #6e6e73; font-size: 14px;
}
.usuario { display: flex; align-items: center; gap: 12px; text-align: right; }
.usuario b { color: #1d1d1f; display: block; font-size: 14px; line-height: 1.2; }
.usuario span.sub { font-size: 12px; color: #6e6e73; }
.avatar {
    width: 36px; height: 36px; border-radius: 50%;
    background: #e8f1fb; color: #0066cc; font-weight: 600; font-size: 13px;
    display: flex; align-items: center; justify-content: center;
}
.banner {
    background: linear-gradient(135deg, #0b2545 0%, #13315c 60%, #0066cc 130%);
    border-radius: 24px; padding: 38px 44px; color: #ffffff; margin-bottom: 18px;
}
.banner .selo {
    display: inline-block; font-size: 11px; letter-spacing: 0.6px;
    text-transform: uppercase; padding: 4px 12px; border-radius: 9999px;
    border: 1px solid rgba(255,255,255,0.35); margin-bottom: 14px;
}
.banner h1 { color: #ffffff; font-size: 48px; margin: 0 0 8px 0; }
.banner h1 em { color: #7db9ff; font-style: normal; }
.banner p { color: rgba(255,255,255,0.82); margin: 0; }
.selo-vivo {
    display: inline-block; font-size: 12px; color: #1e7a3c;
    background: #e3f4e8; border-radius: 9999px; padding: 4px 12px; font-weight: 500;
}
.cartao {
    background: #f5f5f7; border-radius: 18px; padding: 22px 24px;
    min-height: 148px; box-sizing: border-box;
}
.cartao .rotulo { font-size: 14px; color: #6e6e73; margin-bottom: 8px; }
.cartao .valor {
    font-family: -apple-system, "SF Pro Display", "Inter", sans-serif;
    font-size: clamp(22px, 2.2vw, 34px); font-weight: 600;
    letter-spacing: -0.28px; color: #1d1d1f;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.cartao .nota { font-size: 13px; color: #6e6e73; margin-top: 4px; }
.selo-status {
    display: inline-block; padding: 3px 10px; border-radius: 9999px;
    font-size: 12px; font-weight: 500; white-space: nowrap;
}
.st-aprovado { background: #e3f4e8; color: #1f7a3a; }
.st-enviado  { background: #e8f1fb; color: #0066cc; }
.st-rascunho { background: #eeeef0; color: #6e6e73; }
.st-recusado { background: #fdecec; color: #c0392b; }
.st-contrato { background: #efe8fd; color: #5b3cc4; }
.tabela-wrap { width: 100%; overflow-x: auto; }
.tabela { width: 100%; border-collapse: collapse; font-size: 14.5px; }
.tabela th {
    text-align: left; font-size: 12px; color: #6e6e73; font-weight: 500;
    padding: 12px 14px; border-bottom: 1px solid #e0e0e0; background: #f5f5f7;
}
.tabela td { padding: 13px 14px; border-bottom: 1px solid #f0f0f2; color: #1d1d1f; }
.tabela .cod { display: block; font-size: 12px; color: #6e6e73; margin-top: 2px; }
.tabela a.link-drive { color: #0066cc; text-decoration: none; font-weight: 500; }
.tabela a.link-drive:hover { text-decoration: underline; }
.vazio-home { color: #6e6e73; font-size: 14px; padding: 16px 4px; }

/* Atalhos discretos para os módulos */
[class*="st-key-atalho_"] button {
    background: #ffffff !important;
    border: 1px solid #e0e0e0 !important;
    border-radius: 14px !important;
    padding: 10px 14px !important;
    box-shadow: none !important;
}
[class*="st-key-atalho_"] button p {
    color: #1d1d1f !important;
    font-size: 14px !important;
    font-weight: 500 !important;
}
[class*="st-key-atalho_"] button:hover {
    background: #f5f5f7 !important;
    border-color: #c7c7cc !important;
}

/* Botões secundários de seção */
[class*="st-key-btn_sec_"] button {
    background: #f5f5f7 !important;
    border: 1px solid #e0e0e0 !important;
    border-radius: 9999px !important;
    padding: 6px 14px !important;
    min-height: 0 !important;
    box-shadow: none !important;
}
[class*="st-key-btn_sec_"] button p {
    color: #1d1d1f !important;
    font-size: 13px !important;
    font-weight: 500 !important;
}
[class*="st-key-btn_sec_"] button:hover {
    background: #e8f1fb !important;
    border-color: #b8d6f6 !important;
}

/* Botão transparente de atualizar */
[class*="st-key-atualizar_home"] button {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 4px 6px !important;
    min-height: 0 !important;
    color: #6e6e73 !important;
    border-radius: 8px !important;
}
[class*="st-key-atualizar_home"] button span {
    color: #6e6e73 !important;
}
[class*="st-key-atualizar_home"] button:hover {
    background: rgba(0, 0, 0, 0.06) !important;
}
[class*="st-key-atualizar_home"] button:hover span {
    color: #1d1d1f !important;
}
</style>
"""


# ==============================================================================
# Acesso aos dados reais
# ==============================================================================


@st.cache_resource
def obter_servico() -> SheetsService:
    """Abre a conexão com a planilha uma vez só e reaproveita."""
    return SheetsService()


def carregar_clientes(servico: SheetsService) -> list[Cliente]:
    modelos: list[Cliente] = []
    try:
        linhas = servico.listar("clientes")
    except Exception:
        return modelos
    for r in linhas:
        if not str(r.get("id", "")).strip():
            continue
        try:
            modelos.append(Cliente.from_dict(r))
        except ValueError:
            continue
    return modelos


def carregar_orcamentos(servico: SheetsService) -> list[Orcamento]:
    modelos: list[Orcamento] = []
    try:
        linhas = servico.listar("orcamentos")
    except Exception:
        return modelos
    for r in linhas:
        if not str(r.get("id", "")).strip():
            continue
        try:
            modelos.append(Orcamento.from_dict(r))
        except ValueError:
            continue
    return modelos


def carregar_itens(servico: SheetsService) -> list[ItemCusto]:
    modelos: list[ItemCusto] = []
    try:
        linhas = servico.listar("itens_custo")
    except Exception:
        return modelos
    for r in linhas:
        if not str(r.get("id", "")).strip():
            continue
        try:
            modelos.append(ItemCusto.from_dict(r))
        except ValueError:
            continue
    return modelos


def carregar_servicos(servico: SheetsService) -> list[Servico]:
    modelos: list[Servico] = []
    try:
        linhas = servico.listar("servicos")
    except Exception:
        return modelos
    for r in linhas:
        if not str(r.get("id", "")).strip():
            continue
        try:
            modelos.append(Servico.from_dict(r))
        except ValueError:
            continue
    return modelos


def carregar_contratos(servico: SheetsService) -> list[Contrato]:
    modelos: list[Contrato] = []
    try:
        linhas = servico.listar("contratos")
    except Exception:
        return modelos
    if not linhas:
        return modelos

    try:
        valores_exatos = servico.obter_mapa_numerico(
            "contratos", "id", "valor_total"
        )
    except Exception:
        valores_exatos = {}

    for registro in linhas:
        if not str(registro.get("id", "")).strip():
            continue
        dados = dict(registro)
        chave = str(dados.get("id", "")).strip()
        if chave in valores_exatos:
            dados["valor_total"] = valores_exatos[chave]
        try:
            modelos.append(Contrato.from_dict(dados))
        except ValueError:
            continue
    return modelos


def contar_usuarios_ativos(servico: SheetsService) -> int:
    try:
        linhas = servico.listar("usuarios")
    except Exception:
        return 0
    total = 0
    for r in linhas:
        if not str(r.get("id", "")).strip():
            continue
        ativo_txt = str(r.get("ativo", True)).strip().lower()
        if ativo_txt not in ("false", "0", "não", "nao", "n", "no"):
            total += 1
    return total


# ==============================================================================
# Utilitários de formatação e cálculo
# ==============================================================================


def texto_seguro(valor: object) -> str:
    texto = str(valor if valor is not None else "").strip()
    return html.escape(texto) if texto else "—"


def brl(valor: float) -> str:
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def formatar_data(valor: object) -> str:
    texto = str(valor if valor is not None else "").strip()[:10]
    if not texto:
        return "—"
    try:
        return date.fromisoformat(texto).strftime("%d/%m/%Y")
    except ValueError:
        return html.escape(texto)


def iniciais_do_nome(nome: str) -> str:
    partes = str(nome or "").split()
    return "".join(p[0] for p in partes[:2]).upper() or "U"


def html_status(status: str) -> str:
    classe = CLASSES_STATUS.get(status.strip().lower(), "st-rascunho")
    return f"<span class='selo-status {classe}'>{texto_seguro(status)}</span>"


def agrupar_itens_por_orcamento(
    itens: list[ItemCusto],
) -> dict[str, list[ItemCusto]]:
    mapa: dict[str, list[ItemCusto]] = {}
    for item in itens:
        mapa.setdefault(item.orcamento_id, []).append(item)
    return mapa


def calcular_total_orcamento(
    orcamento: Orcamento, itens_por_orc: dict[str, list[ItemCusto]]
) -> float:
    itens_orc = itens_por_orc.get(orcamento.id, [])
    custo_servicos = sum(
        i.quantidade * i.valor_unitario for i in itens_orc if not i.eh_custo_variavel
    )
    custo_variaveis = sum(
        i.quantidade * i.valor_unitario for i in itens_orc if i.eh_custo_variavel
    )
    custo_total = custo_servicos + custo_variaveis
    return custo_total * (1 + orcamento.margem_percentual / 100)


def serie_mensal(
    pares_data_valor: list[tuple[str, float]], rotulo_valor: str
) -> pd.DataFrame:
    totais: dict[str, float] = {}
    for data_iso, valor in pares_data_valor:
        texto = str(data_iso or "").strip()[:10]
        if len(texto) < 7:
            continue
        try:
            chave = date.fromisoformat(texto).strftime("%Y-%m")
        except ValueError:
            continue
        totais[chave] = totais.get(chave, 0.0) + float(valor)

    if not totais:
        return pd.DataFrame()

    meses = sorted(totais.keys())
    return pd.DataFrame(
        {rotulo_valor: [round(totais[m], 2) for m in meses]},
        index=meses,
    )


def cartao(rotulo: str, valor: str, nota: str) -> str:
    return (
        f"<div class='cartao'><div class='rotulo'>{texto_seguro(rotulo)}</div>"
        f"<div class='valor'>{texto_seguro(valor)}</div>"
        f"<div class='nota'>{texto_seguro(nota)}</div></div>"
    )


# ==============================================================================
# Blocos visuais da Home
# ==============================================================================


def desenhar_topo(usuario: str, equipe: str) -> None:
    st.markdown(
        "<div class='topo'>"
        "<div>Workspace &nbsp;›&nbsp; <b style='color:#1d1d1f'>Visão geral</b></div>"
        "<div class='usuario'>"
        f"<div><b>{texto_seguro(usuario)}</b><span class='sub'>{texto_seguro(equipe)}</span></div>"
        f"<div class='avatar'>{html.escape(iniciais_do_nome(usuario))}</div>"
        "</div></div>",
        unsafe_allow_html=True,
    )


def desenhar_banner(usuario: str) -> None:
    st.markdown(
        "<div class='banner'>"
        "<span class='selo'>Painel de gestão</span>"
        f"<h1>Olá, {texto_seguro(usuario)}<em>.</em></h1>"
        "<p>Seu trabalho transforma. A gestão pode ser mais simples.</p>"
        "</div>",
        unsafe_allow_html=True,
    )


def desenhar_atalhos(
    qtd_clientes: int,
    qtd_orcamentos: int,
    qtd_servicos: int,
    qtd_contratos: int,
    qtd_usuarios: int | None,
) -> None:
    atalhos = [
        (f"Clientes · {qtd_clientes}", "pages/1_Clientes.py", "atalho_clientes"),
        (f"Orçamentos · {qtd_orcamentos}", "pages/2_Orcamentos.py", "atalho_orcamentos"),
        (f"Serviços · {qtd_servicos}", "pages/3_Servicos.py", "atalho_servicos"),
        (f"Contratos · {qtd_contratos}", "pages/4_Contratos.py", "atalho_contratos"),
    ]
    if qtd_usuarios is not None:
        atalhos.append(
            (f"Usuários · {qtd_usuarios}", "pages/5_Usuarios.py", "atalho_usuarios")
        )

    colunas = st.columns(len(atalhos))
    for col, (rotulo, rota, chave) in zip(colunas, atalhos):
        if col.button(rotulo, key=chave, use_container_width=True):
            st.switch_page(rota)


def desenhar_cartoes(
    clientes: list[Cliente],
    orcamentos_ativos: list[Orcamento],
    contratos_ativos: list[Contrato],
    itens_por_orc: dict[str, list[ItemCusto]],
) -> None:
    clientes_ativos = [c for c in clientes if c.ativo]
    em_aberto = [
        o for o in orcamentos_ativos if o.status.strip().lower() in ("rascunho", "enviado")
    ]
    aprovados = [
        o for o in orcamentos_ativos if o.status.strip().lower() == "aprovado"
    ]
    valor_aprovados = sum(
        calcular_total_orcamento(o, itens_por_orc) for o in aprovados
    )

    valor_contratado = sum(c.valor_total for c in contratos_ativos)
    com_nf = sum(1 for c in contratos_ativos if c.nome_nota_fiscal)

    colunas = st.columns(4)
    colunas[0].markdown(
        cartao(
            "Clientes ativos",
            str(len(clientes_ativos)),
            f"{len(clientes)} cadastrado(s) no total",
        ),
        unsafe_allow_html=True,
    )
    colunas[1].markdown(
        cartao(
            "Orçamentos ativos",
            str(len(orcamentos_ativos)),
            f"{len(em_aberto)} em aberto · {len(aprovados)} aprovado(s)",
        ),
        unsafe_allow_html=True,
    )
    colunas[2].markdown(
        cartao(
            "Valor contratado",
            brl(valor_contratado),
            f"{len(contratos_ativos)} contrato(s) · {com_nf} com NF",
        ),
        unsafe_allow_html=True,
    )
    colunas[3].markdown(
        cartao(
            "Aguardando contrato",
            str(len(aprovados)),
            f"{brl(valor_aprovados)} pronto(s) para fechar",
        ),
        unsafe_allow_html=True,
    )


def desenhar_pendencias_contrato(
    aprovados: list[Orcamento],
    mapa_clientes: dict[str, str],
    itens_por_orc: dict[str, list[ItemCusto]],
) -> None:
    if not aprovados:
        return

    with st.container(border=True):
        c_tit, c_btn = st.columns([3.4, 1.1], vertical_alignment="center")
        c_tit.markdown(
            f"**Orçamentos aprovados aguardando contrato ({len(aprovados)})**"
        )
        c_tit.caption(
            "Suba o contrato e a Nota Fiscal na página Contratos para arquivar no Google Drive."
        )
        if c_btn.button(
            "Ir para Contratos",
            key="btn_ir_contratos_pend",
            type="primary",
            use_container_width=True,
        ):
            st.switch_page("pages/4_Contratos.py")

        linhas = []
        for orc in aprovados[:5]:
            nome_cli = mapa_clientes.get(orc.cliente_id, orc.cliente_id)
            total = calcular_total_orcamento(orc, itens_por_orc)
            linhas.append(
                f"<tr><td><b>{texto_seguro(orc.descricao)}</b>"
                f"<span class='cod'>{texto_seguro(orc.id)}</span></td>"
                f"<td>{texto_seguro(nome_cli)}</td>"
                f"<td>{formatar_data(orc.data_criacao)}</td>"
                f"<td><b>{brl(total)}</b></td>"
                f"<td>{html_status(orc.status)}</td></tr>"
            )
        st.markdown(
            "<div class='tabela-wrap'><table class='tabela'><thead><tr>"
            "<th>Orçamento</th><th>Cliente</th><th>Data</th><th>Valor final</th><th>Status</th>"
            f"</tr></thead><tbody>{''.join(linhas)}</tbody></table></div>",
            unsafe_allow_html=True,
        )


def desenhar_graficos(
    orcamentos_ativos: list[Orcamento],
    contratos_ativos: list[Contrato],
    itens_por_orc: dict[str, list[ItemCusto]],
) -> None:
    df_contratos = serie_mensal(
        [(c.data_contrato, c.valor_total) for c in contratos_ativos],
        "Valor contratado (R$)",
    )
    df_orcamentos = serie_mensal(
        [
            (o.data_criacao, calcular_total_orcamento(o, itens_por_orc))
            for o in orcamentos_ativos
        ],
        "Valor orçado (R$)",
    )

    esquerda, direita = st.columns([2, 1])
    with esquerda:
        with st.container(border=True):
            st.markdown("**Evolução mensal**")
            aba_ctr, aba_orc = st.tabs(["Contratos fechados", "Orçamentos criados"])
            with aba_ctr:
                if df_contratos.empty:
                    st.markdown(
                        "<div class='vazio-home'>Nenhum contrato fechado ainda. "
                        "Assim que um contrato for registrado em Contratos, o gráfico mensal aparecerá aqui.</div>",
                        unsafe_allow_html=True,
                    )
                else:
                    st.bar_chart(df_contratos, color="#0066cc", height=250)
            with aba_orc:
                if df_orcamentos.empty:
                    st.markdown(
                        "<div class='vazio-home'>Nenhum orçamento ativo cadastrado ainda.</div>",
                        unsafe_allow_html=True,
                    )
                else:
                    st.bar_chart(df_orcamentos, color="#5b3cc4", height=250)

    with direita:
        with st.container(border=True):
            st.markdown("**Status dos orçamentos**")
            st.caption("Distribuição dos orçamentos ativos")
            if not orcamentos_ativos:
                st.markdown(
                    "<div class='vazio-home'>Sem orçamentos ativos para exibir.</div>",
                    unsafe_allow_html=True,
                )
            else:
                contagens: dict[str, int] = {}
                for orc in orcamentos_ativos:
                    rotulo = orc.status.strip() or "Rascunho"
                    contagens[rotulo] = contagens.get(rotulo, 0) + 1
                serie_status = pd.Series(contagens, name="Quantidade")
                st.bar_chart(serie_status, color="#0066cc", height=292)


def desenhar_recentes(
    orcamentos_ativos: list[Orcamento],
    contratos_ativos: list[Contrato],
    mapa_clientes: dict[str, str],
    itens_por_orc: dict[str, list[ItemCusto]],
) -> None:
    aba_orc, aba_ctr = st.tabs(["Orçamentos recentes", "Contratos recentes"])

    with aba_orc:
        with st.container(border=True):
            c_tit, c_btn = st.columns([4.0, 1.0], vertical_alignment="center")
            c_tit.markdown("**Últimos orçamentos ativos**")
            if c_btn.button(
                "Ver todos", key="btn_sec_orcamentos", use_container_width=True
            ):
                st.switch_page("pages/2_Orcamentos.py")

            if not orcamentos_ativos:
                st.markdown(
                    "<div class='vazio-home'>Nenhum orçamento cadastrado ainda. "
                    "Clique em <b>Novo orçamento</b> para criar a primeira proposta.</div>",
                    unsafe_allow_html=True,
                )
            else:
                linhas = []
                for orc in orcamentos_ativos[:6]:
                    nome_cli = mapa_clientes.get(orc.cliente_id, orc.cliente_id)
                    total = calcular_total_orcamento(orc, itens_por_orc)
                    sub = texto_seguro(orc.id)
                    if orc.local_servico:
                        sub += f" · {texto_seguro(orc.local_servico)}"
                    linhas.append(
                        f"<tr><td><b>{texto_seguro(orc.descricao)}</b>"
                        f"<span class='cod'>{sub}</span></td>"
                        f"<td>{texto_seguro(nome_cli)}</td>"
                        f"<td>{formatar_data(orc.data_criacao)}</td>"
                        f"<td><b>{brl(total)}</b></td>"
                        f"<td>{html_status(orc.status)}</td></tr>"
                    )
                st.markdown(
                    "<div class='tabela-wrap'><table class='tabela'><thead><tr>"
                    "<th>Orçamento</th><th>Cliente</th><th>Data</th><th>Valor final</th><th>Status</th>"
                    f"</tr></thead><tbody>{''.join(linhas)}</tbody></table></div>",
                    unsafe_allow_html=True,
                )

    with aba_ctr:
        with st.container(border=True):
            c_tit, c_btn = st.columns([4.0, 1.0], vertical_alignment="center")
            c_tit.markdown("**Últimos contratos fechados**")
            if c_btn.button(
                "Ver todos", key="btn_sec_contratos", use_container_width=True
            ):
                st.switch_page("pages/4_Contratos.py")

            if not contratos_ativos:
                st.markdown(
                    "<div class='vazio-home'>Nenhum contrato registrado ainda.</div>",
                    unsafe_allow_html=True,
                )
            else:
                linhas = []
                for ctr in contratos_ativos[:6]:
                    nome_cli = mapa_clientes.get(ctr.cliente_id, ctr.cliente_id)
                    if ctr.pasta_drive_url.startswith(("http://", "https://")):
                        url_segura = html.escape(ctr.pasta_drive_url, quote=True)
                        link_drive = (
                            f"<a class='link-drive' href='{url_segura}' "
                            "target='_blank' rel='noopener noreferrer'>Abrir pasta ↗</a>"
                        )
                    else:
                        link_drive = "—"

                    linhas.append(
                        f"<tr><td><b>{texto_seguro(ctr.id)}</b>"
                        f"<span class='cod'>Ref. {texto_seguro(ctr.orcamento_id)}</span></td>"
                        f"<td>{texto_seguro(nome_cli)}</td>"
                        f"<td>{formatar_data(ctr.data_contrato)}</td>"
                        f"<td><b>{brl(ctr.valor_total)}</b></td>"
                        f"<td>{texto_seguro(ctr.nome_nota_fiscal)}</td>"
                        f"<td>{link_drive}</td></tr>"
                    )
                st.markdown(
                    "<div class='tabela-wrap'><table class='tabela'><thead><tr>"
                    "<th>Contrato</th><th>Cliente</th><th>Data</th><th>Valor</th>"
                    "<th>Nota Fiscal</th><th>Drive</th>"
                    f"</tr></thead><tbody>{''.join(linhas)}</tbody></table></div>",
                    unsafe_allow_html=True,
                )


# ==============================================================================
# Ponto de entrada
# ==============================================================================


def main() -> None:
    servico = obter_servico()
    exigir_login(servico)

    st.markdown(CSS_HOME, unsafe_allow_html=True)

    usuario = st.session_state.get("usuario_nome", "Usuário")
    equipe = st.session_state.get("usuario_equipe", "Equipe SofiM")

    clientes = carregar_clientes(servico)
    orcamentos = carregar_orcamentos(servico)
    itens = carregar_itens(servico)
    servicos = carregar_servicos(servico)
    contratos = carregar_contratos(servico)
    qtd_usuarios = contar_usuarios_ativos(servico) if eh_admin() else None

    mapa_clientes = {c.id: c.nome_empresa for c in clientes}
    itens_por_orc = agrupar_itens_por_orcamento(itens)

    clientes_ativos = [c for c in clientes if c.ativo]
    orcamentos_ativos = sorted(
        [o for o in orcamentos if o.ativo],
        key=lambda o: (o.data_criacao, o.id),
        reverse=True,
    )
    servicos_ativos = [s for s in servicos if s.ativo]
    contratos_ativos = sorted(
        [c for c in contratos if c.ativo],
        key=lambda c: (c.data_contrato, c.id),
        reverse=True,
    )
    aprovados = [
        o for o in orcamentos_ativos if o.status.strip().lower() == "aprovado"
    ]

    desenhar_topo(usuario, equipe)
    desenhar_banner(usuario)

    c_cta, _ = st.columns([1.2, 3.8])
    if c_cta.button(
        "➕ Novo orçamento",
        key="btn_home_novo_orc",
        type="primary",
        use_container_width=True,
    ):
        st.switch_page("pages/2_Orcamentos.py")

    st.write("")
    desenhar_atalhos(
        len(clientes_ativos),
        len(orcamentos_ativos),
        len(servicos_ativos),
        len(contratos_ativos),
        qtd_usuarios,
    )

    st.write("")
    col_titulo, col_refresh, col_selo = st.columns(
        [3.6, 0.35, 1.05], vertical_alignment="center"
    )
    with col_titulo:
        st.markdown("## Visão geral")
        st.caption("Acompanhe os principais números da sua operação em tempo real.")
    with col_refresh:
        if st.button(
            "",
            icon=":material/refresh:",
            key="atualizar_home",
            help="Atualizar dados da planilha",
        ):
            limpar_cache()
            st.rerun()
    with col_selo:
        st.markdown(
            "<div style='text-align:right'>"
            "<span class='selo-vivo'>● Dados reais</span></div>",
            unsafe_allow_html=True,
        )

    desenhar_cartoes(clientes, orcamentos_ativos, contratos_ativos, itens_por_orc)
    st.write("")
    desenhar_pendencias_contrato(aprovados, mapa_clientes, itens_por_orc)
    st.write("")
    desenhar_graficos(orcamentos_ativos, contratos_ativos, itens_por_orc)
    st.write("")
    desenhar_recentes(
        orcamentos_ativos, contratos_ativos, mapa_clientes, itens_por_orc
    )
    st.caption("SofiM · Gestão para quem transforma.")


main()
