"""Página de catálogo de serviços e precificação Sebrae do CRM SofiM."""
import html
from datetime import date

import pandas as pd
import streamlit as st

from crm_sofim.models.precificacao import ConfigPrecificacao
from crm_sofim.models.servico import Servico, TIPOS_SERVICO, UNIDADES_SERVICO
from crm_sofim.services.auth_service import exigir_login
from crm_sofim.services.sheets_service import SheetsService
from crm_sofim.ui.tema import aplicar_tema

# ==============================================================================
# Configuração inicial, constantes e CSS
# ==============================================================================

aplicar_tema()

ROTULO_TIPO = {"servico": "Serviço", "pacote": "Pacote"}

COLUNAS_TABELA = [2.0, 0.75, 0.9, 0.95, 1.05, 0.7]
ROTULOS_TABELA = [
    "Serviço / Pacote",
    "Tipo",
    "Custo (CSP)",
    "Preço alvo",
    "Praticado / Lucro",
    "",
]

CSS_SERVICOS = """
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
.celula { padding: 10px 0; font-size: 14px; color: #1d1d1f; }
.celula-forte { padding: 10px 0; font-size: 14px; color: #1d1d1f; font-weight: 600; }
.celula-nome {
    padding: 6px 0 6px 16px;
    font-size: 15px;
    color: #1d1d1f;
    font-weight: 600;
    line-height: 1.25;
}
.celula-sub { font-size: 12px; color: #6e6e73; font-weight: 400; margin-top: 2px; }
.vazio { color: #6e6e73; padding: 24px 16px; }

.badge-servico {
    display: inline-block;
    background: #f2f2f7;
    color: #3a3a3c;
    font-size: 12px;
    font-weight: 600;
    padding: 3px 10px;
    border-radius: 9999px;
}
.badge-pacote {
    display: inline-block;
    background: #e8f1fb;
    color: #0066cc;
    font-size: 12px;
    font-weight: 600;
    padding: 3px 10px;
    border-radius: 9999px;
}
.lucro-ok { color: #1f7a3a; font-size: 12px; font-weight: 600; }
.lucro-alerta { color: #b25000; font-size: 12px; font-weight: 600; }
.lucro-baixo { color: #c92a2a; font-size: 12px; font-weight: 600; }

[class*="st-key-editar_srv_"] button,
[class*="st-key-excluir_srv_"] button {
    background: transparent;
    border: none;
    box-shadow: none;
    padding: 4px 8px;
    min-height: 0;
    border-radius: 8px;
    white-space: nowrap;
    overflow: visible;
}
[class*="st-key-editar_srv_"] button:hover,
[class*="st-key-excluir_srv_"] button:hover {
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


# ==============================================================================
# Acesso ao repositório exclusivamente via Models
# ==============================================================================

@st.cache_resource
def obter_servico() -> SheetsService:
    """Abre a conexão com o repositório uma única vez."""
    return SheetsService()


def carregar_servicos(repo: SheetsService) -> list[Servico]:
    """Lê registros de 'servicos' e converte todos para o model Servico."""
    brutos = repo.listar("servicos")
    modelos: list[Servico] = []
    for linha in brutos:
        if not str(linha.get("id", "")).strip():
            continue
        try:
            modelos.append(Servico.from_dict(linha))
        except ValueError:
            continue
    return modelos


def carregar_config_precificacao(
    repo: SheetsService,
) -> tuple[ConfigPrecificacao | None, bool, bool]:
    """Retorna (config, aba_disponivel, ja_salvo)."""
    try:
        linhas = repo.listar("config_precificacao")
    except Exception:
        return None, False, False

    if not linhas:
        return ConfigPrecificacao(), True, False

    try:
        return ConfigPrecificacao.from_dict(linhas[0]), True, True
    except ValueError:
        return ConfigPrecificacao(), True, False


def proximo_id_servico(servicos: list[Servico]) -> str:
    """Gera o próximo código sequencial, por exemplo SRV-003."""
    numeros = []
    for item in servicos:
        partes = item.id.split("-")
        if len(partes) == 2 and partes[1].isdigit():
            numeros.append(int(partes[1]))
    return f"SRV-{max(numeros, default=0) + 1:03d}"


def texto_seguro(valor: object) -> str:
    """Escapa texto para exibição segura em HTML."""
    texto = str(valor).strip() if valor is not None else ""
    return html.escape(texto) if texto else "—"


def formatar_moeda(valor: float) -> str:
    """Formata float no padrão monetário brasileiro."""
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def filtrar(servicos: list[Servico], busca: str, filtro_tipo: str) -> list[Servico]:
    """Filtra serviços ativos por tipo e texto."""
    termo = busca.strip().lower()
    resultado = []
    for item in servicos:
        if filtro_tipo != "Todos" and item.tipo != filtro_tipo:
            continue
        if termo and not (
            termo in item.nome.lower()
            or termo in item.composicao_interna.lower()
            or termo in item.id.lower()
            or termo in item.descricao.lower()
        ):
            continue
        resultado.append(item)
    return resultado


def classe_margem(lucro_pct: float, meta_pct: float) -> str:
    """Define a cor do indicador de margem líquida."""
    if lucro_pct < 0:
        return "lucro-baixo"
    if meta_pct > 0 and lucro_pct >= meta_pct:
        return "lucro-ok"
    return "lucro-alerta"


# ==============================================================================
# Diálogos (cadastro, edição e exclusão via Servico)
# ==============================================================================

@st.dialog("Novo serviço ou pacote", width="large")
def dialog_novo_servico(
    servicos_existentes: list[Servico],
    config: ConfigPrecificacao | None,
) -> None:
    """Cadastra um serviço base ou pacote passando pelo model Servico."""
    repo = obter_servico()
    taxa_hora = config.custo_hora_producao if config else 0.0
    if taxa_hora > 0:
        st.caption(
            f"Rateio Sebrae ativo: **{formatar_moeda(taxa_hora)}/h** "
            f"(MOD {formatar_moeda(config.taxa_mod_hora)} + CIF {formatar_moeda(config.taxa_cif_hora)}). "
            "Se preencher Horas estimadas, o CSP será calculado automaticamente."
        )

    with st.form("form_novo_servico"):
        c1, c2, c3 = st.columns([2.2, 1, 1])
        nome = c1.text_input(
            "Nome (aparece ao cliente)",
            placeholder="Ex.: Pacote Movimento ou Edição de Reel",
        )
        tipo = c2.selectbox(
            "Tipo",
            list(TIPOS_SERVICO),
            format_func=lambda t: ROTULO_TIPO[t],
        )
        unidade = c3.selectbox("Unidade", list(UNIDADES_SERVICO))

        c4, c5, c6, c7 = st.columns(4)
        horas_estimadas = c4.number_input(
            "Horas estimadas",
            min_value=0.0,
            value=0.0,
            step=0.5,
        )
        custo_direto = c5.number_input(
            "Custo direto (R$)",
            min_value=0.0,
            value=0.0,
            step=10.0,
            help="Insumo ou terceiro específico por unidade.",
        )
        custo_base = c6.number_input(
            "Custo manual (R$)",
            min_value=0.0,
            value=0.0,
            step=10.0,
            help="Fallback usado quando Horas estimadas = 0.",
        )
        preco_praticado = c7.number_input(
            "Preço praticado (R$)",
            min_value=0.0,
            value=0.0,
            step=25.0,
            help="Opcional: valor cobrado hoje para comparar com o preço alvo.",
        )

        descricao = st.text_input(
            "Descrição para a proposta (opcional)",
            placeholder="Ex.: Planejamento estratégico, 5 reels, 5 cards e calendário mensal",
        )
        composicao = st.text_input(
            "Composição interna (só você vê)",
            placeholder="Ex.: 2,5h planejamento + 7,5h reels + 3h cards + 2h calendário",
        )
        enviado = st.form_submit_button("Salvar no catálogo", type="primary")

    if enviado:
        try:
            novo_id = proximo_id_servico(servicos_existentes)
            custo_base_salvo = custo_base
            if horas_estimadas > 0 and taxa_hora > 0:
                custo_base_salvo = round(custo_direto + horas_estimadas * taxa_hora, 2)

            modelo = Servico(
                id=novo_id,
                nome=nome,
                descricao=descricao,
                unidade=unidade,
                custo_base=custo_base_salvo,
                composicao_interna=composicao,
                ativo=True,
                tipo=tipo,
                custo_direto=custo_direto,
                horas_estimadas=horas_estimadas,
                preco_praticado=preco_praticado,
            )
            repo.inserir("servicos", modelo.to_dict())
            st.cache_data.clear()
            st.session_state["aviso"] = f"{ROTULO_TIPO[modelo.tipo]} '{modelo.nome}' ({modelo.id}) cadastrado!"
            st.rerun()
        except ValueError as erro:
            st.error(str(erro))


@st.dialog("Editar serviço ou pacote", width="large")
def dialog_editar_servico(
    modelo_atual: Servico,
    config: ConfigPrecificacao | None,
) -> None:
    """Edita um registro do catálogo passando pelo model Servico."""
    repo = obter_servico()
    taxa_hora = config.custo_hora_producao if config else 0.0
    if taxa_hora > 0:
        st.caption(
            f"Rateio Sebrae ativo: **{formatar_moeda(taxa_hora)}/h** "
            f"(MOD + CIF). Ao informar Horas estimadas, o CSP é recalculado."
        )

    idx_tipo = TIPOS_SERVICO.index(modelo_atual.tipo) if modelo_atual.tipo in TIPOS_SERVICO else 0
    idx_unid = (
        UNIDADES_SERVICO.index(modelo_atual.unidade)
        if modelo_atual.unidade in UNIDADES_SERVICO
        else 0
    )

    with st.form(f"form_edit_srv_{modelo_atual.id}"):
        c1, c2, c3 = st.columns([2.2, 1, 1])
        nome = c1.text_input("Nome (aparece ao cliente)", value=modelo_atual.nome)
        tipo = c2.selectbox(
            "Tipo",
            list(TIPOS_SERVICO),
            index=idx_tipo,
            format_func=lambda t: ROTULO_TIPO[t],
        )
        unidade = c3.selectbox("Unidade", list(UNIDADES_SERVICO), index=idx_unid)

        c4, c5, c6, c7 = st.columns(4)
        horas_estimadas = c4.number_input(
            "Horas estimadas",
            min_value=0.0,
            value=max(0.0, modelo_atual.horas_estimadas),
            step=0.5,
        )
        custo_direto = c5.number_input(
            "Custo direto (R$)",
            min_value=0.0,
            value=max(0.0, modelo_atual.custo_direto),
            step=10.0,
        )
        custo_base = c6.number_input(
            "Custo manual (R$)",
            min_value=0.0,
            value=max(0.0, modelo_atual.custo_base),
            step=10.0,
        )
        preco_praticado = c7.number_input(
            "Preço praticado (R$)",
            min_value=0.0,
            value=max(0.0, modelo_atual.preco_praticado),
            step=25.0,
        )

        descricao = st.text_input(
            "Descrição para a proposta (opcional)",
            value=modelo_atual.descricao,
        )
        composicao = st.text_input(
            "Composição interna (só você vê)",
            value=modelo_atual.composicao_interna,
        )
        enviado = st.form_submit_button("Salvar alterações", type="primary")

    if enviado:
        try:
            custo_base_salvo = custo_base
            if horas_estimadas > 0 and taxa_hora > 0:
                custo_base_salvo = round(custo_direto + horas_estimadas * taxa_hora, 2)

            atualizado = Servico(
                id=modelo_atual.id,
                nome=nome,
                descricao=descricao,
                unidade=unidade,
                custo_base=custo_base_salvo,
                composicao_interna=composicao,
                ativo=modelo_atual.ativo,
                tipo=tipo,
                custo_direto=custo_direto,
                horas_estimadas=horas_estimadas,
                preco_praticado=preco_praticado,
            )
            repo.atualizar("servicos", atualizado.id, atualizado.to_dict())
            st.cache_data.clear()
            st.session_state["aviso"] = f"'{atualizado.nome}' ({atualizado.id}) atualizado!"
            st.rerun()
        except ValueError as erro:
            st.error(str(erro))


@st.dialog("Excluir do catálogo")
def dialog_excluir_servico(modelo_atual: Servico) -> None:
    """Desativa o serviço logicamente através do model Servico."""
    st.markdown(
        f"Você vai excluir **{modelo_atual.nome}** (`{modelo_atual.id}`). "
        "Ele sai do catálogo, mas permanece no histórico."
    )
    with st.form(f"form_del_srv_{modelo_atual.id}"):
        palavra = st.text_input(
            "Digite confirmo e aperte Enter",
            key=f"palavra_srv_{modelo_atual.id}",
        )
        enviado = st.form_submit_button("Excluir")

    if enviado:
        if palavra.strip().lower() != "confirmo":
            st.error("Digite exatamente: confirmo")
            return
        try:
            excluido = modelo_atual.desativado()
            obter_servico().atualizar("servicos", excluido.id, excluido.to_dict())
            st.cache_data.clear()
            st.session_state["aviso"] = f"'{excluido.nome}' removido do catálogo."
            st.rerun()
        except ValueError as erro:
            st.error(str(erro))


# ==============================================================================
# Componentes das 3 abas
# ==============================================================================

def desenhar_cabecalho(
    servicos: list[Servico],
    config: ConfigPrecificacao | None,
) -> None:
    esquerda, direita = st.columns([4, 1.15])
    with esquerda:
        st.markdown(
            "<div class='cabecalho-pagina'><div class='sobretitulo'>"
            "Catálogo & Precificação Sebrae</div><h1>Serviços e Pacotes</h1>"
            "<p>Formação de custo (MOD + CIF + direto), mark-up divisor, DRE unitária e ponto de equilíbrio.</p>"
            "</div>",
            unsafe_allow_html=True,
        )
    with direita:
        if st.button("➕ Novo item", use_container_width=True, type="primary"):
            dialog_novo_servico(servicos, config)


def desenhar_cabecalho_tabela() -> None:
    colunas_html = "".join(
        f"<div style='flex:{peso};'>{rotulo}</div>"
        for peso, rotulo in zip(COLUNAS_TABELA, ROTULOS_TABELA)
    )
    st.markdown(
        f"<div class='cabecalho-tabela'>{colunas_html}</div>",
        unsafe_allow_html=True,
    )


def desenhar_aba_catalogo(
    servicos: list[Servico],
    config: ConfigPrecificacao | None,
) -> None:
    with st.container(border=True):
        titulo, btn_atualizar, sel_tipo, campo_busca = st.columns(
            [2.0, 0.3, 1.0, 1.7], vertical_alignment="center"
        )
        titulo.markdown("**Catálogo de serviços e pacotes**")
        if btn_atualizar.button(
            "",
            icon=":material/refresh:",
            key="atualizar_lista_servicos",
            help="Atualizar lista",
        ):
            st.cache_data.clear()
            st.rerun()
        filtro_tipo = sel_tipo.selectbox(
            "Tipo",
            ["Todos", "servico", "pacote"],
            format_func=lambda t: "Todos" if t == "Todos" else ROTULO_TIPO[t],
            label_visibility="collapsed",
        )
        busca = campo_busca.text_input(
            "Buscar",
            placeholder="Buscar serviço ou pacote",
            label_visibility="collapsed",
        )

        desenhar_cabecalho_tabela()

        ativos = [s for s in servicos if s.ativo]
        encontrados = filtrar(ativos, busca, filtro_tipo)
        if not encontrados:
            st.markdown(
                "<div class='vazio'>Nenhum serviço ou pacote encontrado.</div>",
                unsafe_allow_html=True,
            )
            return

        markup_ativo = config is not None and config.markup_divisor > 0
        for indice, item in enumerate(encontrados):
            csp = item.custo_unitario(config)
            preco_alvo = config.calcular_preco_alvo(csp) if markup_ativo else 0.0
            badge_cls = "badge-pacote" if item.tipo == "pacote" else "badge-servico"

            c_nome, c_tipo, c_csp, c_alvo, c_prat, c_acoes = st.columns(
                COLUNAS_TABELA, vertical_alignment="center"
            )
            sub_info = f"{item.id} · {item.unidade}"
            if item.composicao_interna:
                sub_info += f" · {item.composicao_interna}"

            c_nome.markdown(
                f"<div class='celula-nome'>{texto_seguro(item.nome)}"
                f"<div class='celula-sub'>{texto_seguro(sub_info)}</div></div>",
                unsafe_allow_html=True,
            )
            c_tipo.markdown(
                f"<span class='{badge_cls}'>{ROTULO_TIPO[item.tipo]}</span>",
                unsafe_allow_html=True,
            )
            c_csp.markdown(
                f"<div class='celula-forte'>{formatar_moeda(csp)}"
                f"<div class='celula-sub'>{texto_seguro(item.origem_custo(config))}</div></div>",
                unsafe_allow_html=True,
            )
            if preco_alvo > 0:
                c_alvo.markdown(
                    f"<div class='celula-forte'>{formatar_moeda(preco_alvo)}"
                    f"<div class='celula-sub'>Mark-up {config.markup_divisor:.2f}×</div></div>",
                    unsafe_allow_html=True,
                )
            else:
                c_alvo.markdown(
                    "<div class='celula'>—<div class='celula-sub'>Configure o mark-up</div></div>",
                    unsafe_allow_html=True,
                )

            if item.preco_praticado > 0:
                if markup_ativo:
                    dre = config.dre_unitaria(item.preco_praticado, csp)
                    cls = classe_margem(dre["margem_lucro_pct"], config.lucro_desejado_percentual)
                    sub_html = f"<div class='{cls}'>Lucro: {dre['margem_lucro_pct']:.1f}%</div>"
                else:
                    sub_html = "<div class='celula-sub'>Sem DRE configurada</div>"
                c_prat.markdown(
                    f"<div class='celula-forte'>{formatar_moeda(item.preco_praticado)}{sub_html}</div>",
                    unsafe_allow_html=True,
                )
            else:
                c_prat.markdown("<div class='celula'>—</div>", unsafe_allow_html=True)

            with c_acoes:
                b_edit, b_del = st.columns(2, vertical_alignment="center")
                if b_edit.button("✏️", key=f"editar_srv_{item.id}_{indice}", help="Editar"):
                    dialog_editar_servico(item, config)
                if b_del.button("🗑️", key=f"excluir_srv_{item.id}_{indice}", help="Excluir"):
                    dialog_excluir_servico(item)


def desenhar_aba_config(
    config: ConfigPrecificacao | None,
    aba_disponivel: bool,
    ja_salvo: bool,
) -> None:
    if not aba_disponivel:
        st.warning(
            "A aba **`config_precificacao`** ainda não foi criada na planilha. "
            "Crie-a com a linha 1: "
            "`id | faturamento_medio_mensal | mod_mensal | cif_mensal | horas_produtivas_mes | "
            "despesas_fixas_mensais | depreciacao_mensal | tributos_percentual | "
            "comissao_percentual | lucro_desejado_percentual | atualizado_em`."
        )
        return

    cfg = config or ConfigPrecificacao()

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("MOD / hora", formatar_moeda(cfg.taxa_mod_hora))
    m2.metric("CIF / hora", formatar_moeda(cfg.taxa_cif_hora))
    m3.metric("Custo-hora (MOD + CIF)", formatar_moeda(cfg.custo_hora_producao))
    m4.metric(
        "Mark-up Divisor Sebrae",
        f"{cfg.markup_divisor:.3f}×" if cfg.markup_divisor > 0 else "—",
        delta=f"Soma sobre receita: {cfg.soma_percentuais_receita:.1f}%",
        delta_color="off",
    )

    if cfg.faturamento_medio_mensal <= 0:
        st.info(
            "Preencha o **faturamento médio mensal** para que as despesas fixas "
            "entrem corretamente como % sobre a receita no mark-up divisor do Sebrae."
        )

    with st.container(border=True):
        st.markdown("**Parâmetros globais mensais (Método Sebrae)**")
        with st.form("form_config_precificacao"):
            st.caption("1. Custos de produção (rateados pelas horas produtivas/mês)")
            c1, c2, c3 = st.columns(3)
            mod_mensal = c1.number_input(
                "MOD mensal (R$)",
                min_value=0.0,
                value=cfg.mod_mensal,
                step=100.0,
                help="Folha/pró-labore produtivo + encargos de quem executa os serviços.",
            )
            cif_mensal = c2.number_input(
                "CIF mensal (R$)",
                min_value=0.0,
                value=cfg.cif_mensal,
                step=50.0,
                help="Custos indiretos da produção (softwares de edição, depreciação de câmera/PC, energia).",
            )
            horas_produtivas = c3.number_input(
                "Horas produtivas / mês",
                min_value=1.0,
                value=max(1.0, cfg.horas_produtivas_mes),
                step=5.0,
                help="Horas efetivamente faturáveis (ex.: 80 a 120 h/mês).",
            )

            st.caption("2. Despesas de gestão/vendas e receita média (base do Mark-up)")
            d1, d2, d3 = st.columns(3)
            faturamento_medio = d1.number_input(
                "Faturamento médio mensal (R$)",
                min_value=0.0,
                value=cfg.faturamento_medio_mensal,
                step=500.0,
            )
            despesas_fixas = d2.number_input(
                "Despesas fixas mensais (R$)",
                min_value=0.0,
                value=cfg.despesas_fixas_mensais,
                step=100.0,
                help="Aluguel adm, contador, marketing, internet, pró-labore adm.",
            )
            depreciacao = d3.number_input(
                "Depreciação mensal (R$)",
                min_value=0.0,
                value=cfg.depreciacao_mensal,
                step=50.0,
                help="Gasto não desembolsável: subtraído no Ponto de Equilíbrio Financeiro.",
            )

            st.caption("3. Percentuais sobre a receita bruta (%)")
            p1, p2, p3 = st.columns(3)
            tributos_pct = p1.number_input(
                "Tributos efetivos (%)",
                min_value=0.0,
                max_value=99.0,
                value=cfg.tributos_percentual,
                step=0.5,
                help="Alíquota sobre a receita bruta confirmada com seu contador.",
            )
            comissao_pct = p2.number_input(
                "Comissões / taxas (%)",
                min_value=0.0,
                max_value=99.0,
                value=cfg.comissao_percentual,
                step=0.5,
            )
            lucro_pct = p3.number_input(
                "Lucro líquido desejado (%)",
                min_value=0.0,
                max_value=99.0,
                value=cfg.lucro_desejado_percentual,
                step=1.0,
            )

            salvar = st.form_submit_button("Salvar parâmetros Sebrae", type="primary")

        if salvar:
            try:
                novo_cfg = ConfigPrecificacao(
                    id="CFG-001",
                    faturamento_medio_mensal=faturamento_medio,
                    mod_mensal=mod_mensal,
                    cif_mensal=cif_mensal,
                    horas_produtivas_mes=horas_produtivas,
                    despesas_fixas_mensais=despesas_fixas,
                    depreciacao_mensal=depreciacao,
                    tributos_percentual=tributos_pct,
                    comissao_percentual=comissao_pct,
                    lucro_desejado_percentual=lucro_pct,
                    atualizado_em=date.today().isoformat(),
                )
                repo = obter_servico()
                if ja_salvo:
                    repo.atualizar("config_precificacao", novo_cfg.id, novo_cfg.to_dict())
                else:
                    repo.inserir("config_precificacao", novo_cfg.to_dict())
                st.cache_data.clear()
                st.session_state["aviso"] = (
                    f"Parâmetros salvos! Mark-up divisor atualizado para {novo_cfg.markup_divisor:.3f}×."
                )
                st.rerun()
            except ValueError as erro:
                st.error(str(erro))


def desenhar_aba_simulador(
    servicos: list[Servico],
    config: ConfigPrecificacao | None,
) -> None:
    if config is None:
        st.info("Configure a aba **Custos e Mark-up (Sebrae)** primeiro para usar o simulador.")
        return

    ativos = [s for s in servicos if s.ativo]

    with st.container(border=True):
        st.markdown("**1. DRE Gerencial Unitária (Preço Alvo vs. Preço Praticado)**")
        opcoes = ["(Simulação manual)"] + [f"{s.id} — {s.nome}" for s in ativos]
        escolha = st.selectbox("Selecionar item do catálogo", opcoes)

        item_sel = None
        if escolha != "(Simulação manual)":
            id_sel = escolha.split(" — ", 1)[0]
            item_sel = next((s for s in ativos if s.id == id_sel), None)

        custo_padrao = item_sel.custo_unitario(config) if item_sel else 500.0
        alvo_padrao = config.calcular_preco_alvo(custo_padrao)
        praticado_padrao = (
            item_sel.preco_praticado
            if item_sel and item_sel.preco_praticado > 0
            else (alvo_padrao if alvo_padrao > 0 else custo_padrao * 1.5)
        )

        s1, s2 = st.columns(2)
        custo_sim = s1.number_input(
            "Custo unitário / CSP (R$)",
            min_value=0.0,
            value=max(0.0, custo_padrao),
            step=10.0,
        )
        preco_sim = s2.number_input(
            "Preço de venda simulado (R$)",
            min_value=0.0,
            value=max(0.0, praticado_padrao),
            step=25.0,
        )

        preco_alvo = config.calcular_preco_alvo(custo_sim)
        dre_sim = config.dre_unitaria(preco_sim, custo_sim)
        dre_alvo = config.dre_unitaria(preco_alvo, custo_sim) if preco_alvo > 0 else None

        linhas_dre = [
            {
                "Linha": "Preço de venda",
                "Simulado (R$)": formatar_moeda(dre_sim["preco_venda"]),
                "Preço Alvo Sebrae (R$)": formatar_moeda(dre_alvo["preco_venda"]) if dre_alvo else "—",
            },
            {
                "Linha": f"(-) Tributos ({config.tributos_percentual:.1f}%)",
                "Simulado (R$)": formatar_moeda(-dre_sim["tributos"]),
                "Preço Alvo Sebrae (R$)": formatar_moeda(-dre_alvo["tributos"]) if dre_alvo else "—",
            },
            {
                "Linha": f"(-) Comissões ({config.comissao_percentual:.1f}%)",
                "Simulado (R$)": formatar_moeda(-dre_sim["comissoes"]),
                "Preço Alvo Sebrae (R$)": formatar_moeda(-dre_alvo["comissoes"]) if dre_alvo else "—",
            },
            {
                "Linha": "(-) Custo unitário (CSP)",
                "Simulado (R$)": formatar_moeda(-dre_sim["custo_unitario"]),
                "Preço Alvo Sebrae (R$)": formatar_moeda(-dre_alvo["custo_unitario"]) if dre_alvo else "—",
            },
            {
                "Linha": f"(-) Despesas fixas ({config.percentual_despesas:.1f}%)",
                "Simulado (R$)": formatar_moeda(-dre_sim["despesas"]),
                "Preço Alvo Sebrae (R$)": formatar_moeda(-dre_alvo["despesas"]) if dre_alvo else "—",
            },
            {
                "Linha": "= Lucro líquido unitário",
                "Simulado (R$)": f"{formatar_moeda(dre_sim['lucro'])} ({dre_sim['margem_lucro_pct']:.1f}%)",
                "Preço Alvo Sebrae (R$)": (
                    f"{formatar_moeda(dre_alvo['lucro'])} ({dre_alvo['margem_lucro_pct']:.1f}%)"
                    if dre_alvo
                    else "—"
                ),
            },
        ]
        st.dataframe(pd.DataFrame(linhas_dre), hide_index=True, use_container_width=True)

    st.write("")

    with st.container(border=True):
        st.markdown("**2. Ponto de Equilíbrio Contábil e Financeiro (Ticket Médio)**")
        precos_ref = [
            s.preco_praticado if s.preco_praticado > 0 else config.calcular_preco_alvo(s.custo_unitario(config))
            for s in ativos
        ]
        precos_validos = [p for p in precos_ref if p > 0]
        ticket_sugerido = sum(precos_validos) / len(precos_validos) if precos_validos else 750.0

        pe1, pe2, pe3 = st.columns(3)
        ticket_medio = pe1.number_input(
            "Ticket médio por cliente (R$)",
            min_value=0.0,
            value=round(ticket_sugerido, 2),
            step=25.0,
        )
        custo_var_unit = pe2.number_input(
            "Gasto variável médio / cliente (R$)",
            min_value=0.0,
            value=0.0,
            step=10.0,
            help="Ex.: deslocamento, alimentação ou freelancer pontual por contrato.",
        )
        mod_cif_fixos = pe3.checkbox(
            "Incluir MOD e CIF nos gastos fixos",
            value=True,
            help="Deixe marcado se a equipe/pró-labore e softwares são pagos todo mês independentemente das vendas.",
        )

        pe = config.ponto_equilibrio(
            ticket_medio=ticket_medio,
            custo_variavel_unitario=custo_var_unit,
            incluir_mod_cif_nos_fixos=mod_cif_fixos,
        )
        if not pe["viavel"]:
            st.error("A margem de contribuição unitária ficou menor ou igual a zero. Ajuste o ticket médio ou os custos.")
            return

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Margem de Contribuição / cliente", formatar_moeda(pe["mcu"]))
        k2.metric(
            "PE Contábil",
            f"{pe['pe_contabil']} clientes",
            delta=formatar_moeda(pe["fat_pe_contabil"]),
            delta_color="off",
        )
        k3.metric(
            "PE Financeiro (sem deprec.)",
            f"{pe['pe_financeiro']} clientes",
            delta=formatar_moeda(pe["fat_pe_financeiro"]),
            delta_color="off",
        )
        k4.metric("Gastos fixos (caixa)", formatar_moeda(pe["gastos_fixos_financeiro"]))


# ==============================================================================
# Ponto de entrada
# ==============================================================================

def main() -> None:
    repo = obter_servico()
    exigir_login(repo)

    st.markdown(CSS_SERVICOS, unsafe_allow_html=True)

    if "aviso" in st.session_state:
        st.success(st.session_state.pop("aviso"))

    servicos = carregar_servicos(repo)
    config, aba_disponivel, ja_salvo = carregar_config_precificacao(repo)

    desenhar_cabecalho(servicos, config if aba_disponivel else None)

    aba_catalogo, aba_config, aba_simulador = st.tabs(
        [
            "Catálogo e pacotes",
            "Custos e Mark-up (Sebrae)",
            "Simulador e Ponto de Equilíbrio",
        ]
    )
    with aba_catalogo:
        desenhar_aba_catalogo(servicos, config if aba_disponivel else None)
    with aba_config:
        desenhar_aba_config(config, aba_disponivel, ja_salvo)
    with aba_simulador:
        desenhar_aba_simulador(servicos, config if aba_disponivel else None)

    st.caption("SofiM · Gestão para quem transforma.")


main()
