"""Página inicial do CRM Sofim: banner, indicadores, gráficos e recentes."""
import pandas as pd
import streamlit as st

from crm_sofim.services.auth_service import exigir_login
from crm_sofim.services.sheets_service import SheetsService
from crm_sofim.ui.tema import aplicar_tema

st.set_page_config(page_title="Início | Sofim", page_icon="📋", layout="wide")
aplicar_tema()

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
    border-radius: 24px; padding: 40px 44px; color: #ffffff; margin-bottom: 32px;
}
.banner .selo {
    display: inline-block; font-size: 11px; letter-spacing: 0.6px;
    text-transform: uppercase; padding: 4px 12px; border-radius: 9999px;
    border: 1px solid rgba(255,255,255,0.35); margin-bottom: 14px;
}
.banner h1 { color: #ffffff; font-size: 52px; margin: 0 0 8px 0; }
.banner h1 em { color: #7db9ff; font-style: normal; }
.banner p { color: rgba(255,255,255,0.8); margin: 0; }
.demo {
    display: inline-block; font-size: 12px; color: #6e6e73;
    background: #f5f5f7; border-radius: 9999px; padding: 4px 12px;
}
.cartao { background: #f5f5f7; border-radius: 18px; padding: 22px 24px; min-height: 150px; box-sizing: border-box; }
.cartao .rotulo { font-size: 14px; color: #6e6e73; margin-bottom: 8px; }
.cartao .valor {
    font-family: -apple-system, "SF Pro Display", "Inter", sans-serif;
    font-size: clamp(22px, 2.2vw, 34px); font-weight: 600; letter-spacing: -0.28px; color: #1d1d1f;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.cartao .nota { font-size: 13px; color: #6e6e73; margin-top: 2px; }
.selo-status {
    display: inline-block; padding: 2px 10px; border-radius: 9999px;
    font-size: 12px; font-weight: 500;
}
.st-aprovado { background: #e3f4e8; color: #1e7a3c; }
.st-enviado { background: #e8f1fb; color: #0066cc; }
.st-rascunho { background: #eeeef0; color: #6e6e73; }
.tabela { width: 100%; border-collapse: collapse; font-size: 15px; }
.tabela th {
    text-align: left; font-size: 12px; color: #6e6e73; font-weight: 500;
    padding: 12px 16px; border-bottom: 1px solid #e0e0e0; background: #f5f5f7;
}
.tabela td { padding: 14px 16px; border-bottom: 1px solid #f0f0f2; }
.tabela .cod { display: block; font-size: 12px; color: #6e6e73; }
</style>
"""

CLASSES_STATUS = {
    "Aprovado": "st-aprovado",
    "Enviado": "st-enviado",
    "Rascunho": "st-rascunho",
}


@st.cache_resource
def obter_servico() -> SheetsService:
    """Abre a conexão com a planilha uma vez só e reaproveita."""
    return SheetsService()


def brl(valor: float) -> str:
    """Formata um número como moeda brasileira, por exemplo R$ 6.100,00."""
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def iniciais_do_nome(nome: str) -> str:
    """Devolve até duas iniciais em maiúsculo a partir do nome."""
    return "".join(parte[0] for parte in nome.split()[:2]).upper()


def orcamentos_demo() -> pd.DataFrame:
    """Orçamentos de exemplo (modo demonstração) até existirem na planilha."""
    return pd.DataFrame(
        [
            ("Oficina de impacto social", "ORC-104", "Instituto Raízes",
             "25/06/2025", 2460.00, "Aprovado"),
            ("Consultoria de projetos", "ORC-103", "Coletivo Horizonte",
             "24/06/2025", 3800.00, "Enviado"),
            ("Facilitação de encontro", "ORC-102", "Rede Bem Comum",
             "22/06/2025", 1800.00, "Rascunho"),
            ("Formação de lideranças", "ORC-101", "Fundação Entre Nós",
             "20/06/2025", 6100.00, "Aprovado"),
        ],
        columns=["Orçamento", "Código", "Cliente", "Data", "Valor", "Status"],
    )


def receita_demo() -> pd.DataFrame:
    """Receita mensal de exemplo (modo demonstração) para o gráfico de área."""
    return pd.DataFrame(
        {
            "Mês": ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun"],
            "Receita": [4000, 8500, 7000, 13500, 12500, 17500],
        }
    ).set_index("Mês")


def cartao(rotulo: str, valor: str, nota: str) -> str:
    """Monta o HTML de um cartão de indicador."""
    return (
        f'<div class="cartao"><div class="rotulo">{rotulo}</div>'
        f'<div class="valor">{valor}</div><div class="nota">{nota}</div></div>'
    )


def desenhar_topo(usuario: str, equipe: str) -> None:
    """Mostra o caminho da página e o bloco do usuário logado."""
    st.markdown(
        f"""
<div class="topo">
  <div>Workspace &nbsp;›&nbsp; <b style="color:#1d1d1f">Visão geral</b></div>
  <div class="usuario">
    <div><b>{usuario}</b><span class="sub">{equipe}</span></div>
    <div class="avatar">{iniciais_do_nome(usuario)}</div>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )


def desenhar_banner(usuario: str) -> None:
    """Mostra a tarja principal com o nome da pessoa e o botão de novo orçamento."""
    st.markdown(
        f"""
<div class="banner">
  <span class="selo">Painel de gestão</span>
  <h1>Olá, {usuario}<em>.</em></h1>
  <p>Seu trabalho transforma. A gestão pode ser mais simples.</p>
</div>
""",
        unsafe_allow_html=True,
    )
    if st.button("➕ Novo orçamento"):
        st.switch_page("pages/2_Orcamentos.py")


def desenhar_cartoes(
    total_clientes: int,
    orcamentos: pd.DataFrame,
    pagamentos: list[dict],
) -> None:
    """Mostra indicadores calculados com os dados reais."""
    aprovados = int((orcamentos["Status"] == "Aprovado").sum())

    receita_paga = sum(
        float(p.get("valor") or 0)
        for p in pagamentos
        if str(p.get("status", "")).strip().lower() == "pago"
    )

    notas_emitidas = sum(
        1 for p in pagamentos
        if str(p.get("nf_emitida", "")).strip().lower()
        in ("true", "1", "sim")
    )

    notas_pendentes = sum(
        1 for p in pagamentos
        if str(p.get("status", "")).strip().lower() == "pago"
        and str(p.get("nf_emitida", "")).strip().lower()
        not in ("true", "1", "sim")
    )

    colunas = st.columns(4)

    colunas[0].markdown(
        cartao("Clientes cadastrados", str(total_clientes), "Na base de clientes"),
        unsafe_allow_html=True,
    )
    colunas[1].markdown(
        cartao("Orçamentos criados", str(len(orcamentos)), f"{aprovados} aprovados"),
        unsafe_allow_html=True,
    )
    colunas[2].markdown(
        cartao("Receita recebida", brl(receita_paga), "Pagamentos com status pago"),
        unsafe_allow_html=True,
    )
    colunas[3].markdown(
        cartao("Notas fiscais", str(notas_emitidas), f"{notas_pendentes} aguardando emissão"),
        unsafe_allow_html=True,
    )


def desenhar_graficos(receita: pd.DataFrame, orcamentos: pd.DataFrame) -> None:
    """Mostra o gráfico de receita e o de status dos orçamentos."""
    esquerda, direita = st.columns([2, 1])
    with esquerda:
        with st.container(border=True):
            st.markdown("**Receita ao longo do tempo**")
            st.caption("Valores recebidos por mês")
            st.area_chart(receita, color="#0066cc", height=260)
    with direita:
        with st.container(border=True):
            st.markdown("**Status dos orçamentos**")
            st.caption("Distribuição por etapa")
            st.bar_chart(
                orcamentos["Status"].value_counts(), color="#0066cc", height=260
            )


def desenhar_recentes(orcamentos: pd.DataFrame) -> None:
    """Mostra a tabela com os orçamentos mais recentes."""
    linhas = "".join(
        f"<tr><td><b>{r['Orçamento']}</b><span class='cod'>{r['Código']}</span></td>"
        f"<td>{r['Cliente']}</td><td>{r['Data']}</td><td><b>{brl(r['Valor'])}</b></td>"
        f"<td><span class='selo-status {CLASSES_STATUS[r['Status']]}'>"
        f"{r['Status']}</span></td></tr>"
        for _, r in orcamentos.iterrows()
    )
    with st.container(border=True):
        st.markdown("**Orçamentos recentes**")
        st.caption("Os últimos documentos da sua equipe.")
        st.markdown(
            "<table class='tabela'><thead><tr><th>Orçamento</th><th>Cliente</th>"
            "<th>Data</th><th>Valor</th><th>Status</th></tr></thead>"
            f"<tbody>{linhas}</tbody></table>",
            unsafe_allow_html=True,
        )


def main() -> None:
    """Monta a página inicial inteira."""
    servico = obter_servico()
    exigir_login(servico)

    st.markdown(CSS_HOME, unsafe_allow_html=True)

    usuario = st.session_state["usuario_nome"]
    equipe = st.session_state.get("usuario_equipe", "Equipe Sofim")

    clientes = servico.listar("clientes")
    orcamentos = orcamentos_demo()
    receita = receita_demo()

    desenhar_topo(usuario, equipe)
    desenhar_banner(usuario)

    coluna_titulo, coluna_demo = st.columns([4, 1])
    with coluna_titulo:
        st.markdown("## Visão geral")
        st.caption("Acompanhe os principais números da sua operação.")
    with coluna_demo:
        st.markdown(
            '<div style="text-align:right">'
            '<span class="demo">● Modo demonstração</span></div>',
            unsafe_allow_html=True,
        )

    # Pagamentos ainda não são carregados de uma fonte real; usar lista vazia evita erro.
    desenhar_cartoes(len(clientes), orcamentos, pagamentos=[])
    st.write("")
    desenhar_graficos(receita, orcamentos)
    desenhar_recentes(orcamentos)
    st.caption("Sofim · Gestão para quem transforma.")


main()
