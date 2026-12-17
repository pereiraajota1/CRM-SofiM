"""Página de orçamentos do CRM SofiM: serviços, custos variáveis, margem final e PDF."""
from datetime import date

import streamlit as st

from crm_sofim.models.cliente import Cliente
from crm_sofim.models.item_custo import ItemCusto
from crm_sofim.models.orcamento import Orcamento
from crm_sofim.models.servico import Servico, UNIDADES_SERVICO
from crm_sofim.services.auth_service import exigir_login
from crm_sofim.services.pdf_service import (
    calcular_totais_orcamento,
    gerar_pdf_orcamento,
    itens_do_orcamento,
)
from crm_sofim.services.sheets_service import SheetsService, limpar_cache
from crm_sofim.ui.tema import (
    aplicar_css_pagina,
    aplicar_tema,
    desenhar_cabecalho_pagina,
    desenhar_cabecalho_tabela,
    formatar_data,
    formatar_moeda,
    texto_seguro,
)

# ==============================================================================
# Configuração inicial, constantes e CSS específico da página
# ==============================================================================

aplicar_tema()

COLUNAS_ORCAMENTOS = [1.3, 1.0, 0.8, 0.8, 0.8, 0.9]
ROTULOS_ORCAMENTOS = ["Orçamento", "Cliente", "Data", "Valor", "Status", ""]

CSS_ORCAMENTOS = """
<style>
.etiqueta {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 9999px;
    font-size: 12px;
    font-weight: 500;
}
.etiqueta-rascunho { background: #f0f0f3; color: #6e6e73; }
.etiqueta-enviado { background: #fff4d6; color: #8a6100; }
.etiqueta-aprovado { background: #e3f4e6; color: #1f7a3a; }
.etiqueta-recusado { background: #fde8e8; color: #b42318; }

.resumo-financeiro {
    background: #f5f5f7;
    border-radius: 14px;
    padding: 16px 20px;
    font-size: 14px;
    color: #6e6e73;
    margin: 12px 0 16px 0;
}
.resumo-financeiro .linha-resumo {
    display: flex;
    justify-content: space-between;
    margin-bottom: 6px;
}
.resumo-financeiro .linha-total {
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-top: 1px solid #e0e0e0;
    padding-top: 10px;
    margin-top: 8px;
    font-size: 16px;
    color: #1d1d1f;
}
.resumo-financeiro .linha-total strong { font-size: 22px; color: #0066cc; }

[class*="st-key-baixar_"] button,
[class*="st-key-editar_"] button,
[class*="st-key-excluir_"] button,
[class*="st-key-tirar_"] button {
    background: transparent;
    border: none;
    padding: 4px 8px;
    min-height: 0;
    border-radius: 8px;
}
[class*="st-key-baixar_"] button:hover,
[class*="st-key-editar_"] button:hover,
[class*="st-key-excluir_"] button:hover,
[class*="st-key-tirar_"] button:hover {
    background: #e8f1fb;
}
</style>
"""

STATUS_CLASSE = {
    "rascunho": "etiqueta-rascunho",
    "enviado": "etiqueta-enviado",
    "aprovado": "etiqueta-aprovado",
    "contrato gerado": "etiqueta-aprovado",
    "recusado": "etiqueta-recusado",
}
STATUS_OPCOES = ["Rascunho", "Enviado", "Aprovado", "Contrato gerado", "Recusado"]
CATEGORIAS_VARIAVEIS = [
    "Deslocamento",
    "Alimentação",
    "Aluguel / Locação",
    "Terceiros / Freela",
    "Materiais",
]


# ==============================================================================
# Dados e utilitários (via models e repositório)
# ==============================================================================

@st.cache_resource
def obter_servico() -> SheetsService:
    """Abre a conexão com a planilha uma vez só e reaproveita."""
    return SheetsService()


def carregar_clientes(servico: SheetsService) -> list[Cliente]:
    """Lê todos os registros da tabela 'clientes' como objetos Cliente."""
    return [Cliente.from_dict(r) for r in servico.listar("clientes")]


def carregar_orcamentos(servico: SheetsService) -> list[Orcamento]:
    """Lê todos os registros da tabela 'orcamentos' como objetos Orcamento."""
    return [Orcamento.from_dict(r) for r in servico.listar("orcamentos")]


def carregar_itens(servico: SheetsService) -> list[ItemCusto]:
    """Lê todos os registros da tabela 'itens_custo' como objetos ItemCusto."""
    return [ItemCusto.from_dict(r) for r in servico.listar("itens_custo")]


def carregar_servicos(servico: SheetsService) -> list[Servico]:
    """Lê todos os registros da tabela 'servicos' como objetos Servico."""
    return [Servico.from_dict(r) for r in servico.listar("servicos")]


def proximos_codigos(
    servico: SheetsService, aba: str, prefixo: str, quantidade: int = 1
) -> list[str]:
    """Gera sequência de códigos no padrão PREFIXO-001."""
    numeros = []
    for registro in servico.listar(aba):
        partes = str(registro.get("id", "")).split("-")
        if len(partes) == 2 and partes[1].isdigit():
            numeros.append(int(partes[1]))
    inicio = max(numeros, default=0) + 1
    return [f"{prefixo}-{n:03d}" for n in range(inicio, inicio + quantidade)]


def nome_do_cliente(
    mapa_clientes: dict[str, Cliente], cliente_id: str
) -> str:
    """Retorna o nome fantasia do cliente ou o próprio ID como fallback."""
    cliente = mapa_clientes.get(cliente_id)
    if cliente and cliente.nome_empresa:
        return cliente.nome_empresa
    return cliente_id


def opcoes_de_clientes(clientes: list[Cliente]) -> dict[str, str]:
    """Retorna mapa {id: nome_empresa} apenas de clientes ativos."""
    return {
        c.id: (c.nome_empresa or c.id)
        for c in clientes
        if c.ativo
    }


def calcular_valor(orcamento: Orcamento, itens: list[ItemCusto]) -> float:
    """Retorna apenas o valor final com margem para exibição na lista."""
    return calcular_totais_orcamento(orcamento, itens)[2]


def etiqueta_status(status: str) -> str:
    """Renderiza badge colorido conforme o status do orçamento."""
    texto = status.strip()
    classe = STATUS_CLASSE.get(texto.lower(), "etiqueta-rascunho")
    return f"<span class='etiqueta {classe}'>{texto_seguro(texto.capitalize())}</span>"


def filtrar(
    orcamentos: list[Orcamento], busca: str, mapa_clientes: dict[str, Cliente]
) -> list[Orcamento]:
    """Filtra orçamentos por descrição, código ou nome do cliente."""
    termo = busca.strip().lower()
    if not termo:
        return orcamentos
    return [
        o
        for o in orcamentos
        if termo in o.descricao.lower()
        or termo in o.id.lower()
        or termo in nome_do_cliente(mapa_clientes, o.cliente_id).lower()
    ]


def limpar_chaves(prefixo: str) -> None:
    """Remove do session_state todas as chaves com o prefixo informado."""
    for chave in list(st.session_state.keys()):
        if chave.startswith(prefixo):
            del st.session_state[chave]


def resumo_lista_itens(
    itens: list[dict], margem: float
) -> tuple[float, float, float, float]:
    """Devolve (custo_fixo, custo_variavel, custo_total, valor_final)."""
    custo_fixo = sum(
        i["quantidade"] * i["valor_unitario"]
        for i in itens
        if i.get("tipo_item", "servico") == "servico"
    )
    custo_var = sum(
        i["quantidade"] * i["valor_unitario"]
        for i in itens
        if i.get("tipo_item") == "custo_variavel"
    )
    custo_total = custo_fixo + custo_var
    valor_final = custo_total * (1 + margem / 100)
    return custo_fixo, custo_var, custo_total, valor_final


# ==============================================================================
# Callbacks e blocos de itens do formulário
# ==============================================================================

def adicionar_servico_catalogo(
    prefixo: str, mapa_servicos: dict[str, Servico]
) -> None:
    """Adiciona um serviço ativo do catálogo à lista em edição."""
    srv_id = st.session_state.get(f"{prefixo}_srv_sel")
    qtd = st.session_state.get(f"{prefixo}_srv_qtd", 1.0)
    if not srv_id or srv_id not in mapa_servicos:
        st.session_state[f"{prefixo}_aviso_srv"] = "Selecione um serviço válido."
        return
    if qtd <= 0:
        st.session_state[f"{prefixo}_aviso_srv"] = "A quantidade deve ser maior que zero."
        return
    srv = mapa_servicos[srv_id]
    st.session_state[f"{prefixo}_itens"].append(
        {
            "descricao": srv.nome,
            "categoria": "serviço",
            "quantidade": qtd,
            "unidade": srv.unidade or "serviço",
            "valor_unitario": srv.custo_base,
            "tipo_item": "servico",
        }
    )
    st.session_state[f"{prefixo}_aviso_srv"] = ""
    st.session_state[f"{prefixo}_srv_qtd"] = 1.0


def adicionar_custo_variavel(prefixo: str) -> None:
    """Adiciona uma linha de custo variável interno à lista em edição."""
    descricao = st.session_state.get(f"{prefixo}_var_desc", "").strip()
    quantidade = st.session_state.get(f"{prefixo}_var_qtd", 1.0)
    valor = st.session_state.get(f"{prefixo}_var_val", 0.0)
    if not descricao:
        st.session_state[f"{prefixo}_aviso_var"] = "Descreva o custo variável antes de adicionar."
        return
    if quantidade <= 0:
        st.session_state[f"{prefixo}_aviso_var"] = "A quantidade deve ser maior que zero."
        return
    st.session_state[f"{prefixo}_itens"].append(
        {
            "descricao": descricao,
            "categoria": st.session_state[f"{prefixo}_var_cat"],
            "quantidade": quantidade,
            "unidade": st.session_state[f"{prefixo}_var_un"],
            "valor_unitario": valor,
            "tipo_item": "custo_variavel",
        }
    )
    st.session_state[f"{prefixo}_aviso_var"] = ""
    st.session_state[f"{prefixo}_var_desc"] = ""
    st.session_state[f"{prefixo}_var_qtd"] = 1.0
    st.session_state[f"{prefixo}_var_val"] = 0.0


def tirar_item(prefixo: str, posicao: int) -> None:
    """Remove o item na posição indicada da lista em edição."""
    itens = st.session_state.get(f"{prefixo}_itens", [])
    if 0 <= posicao < len(itens):
        itens.pop(posicao)


def desenhar_itens_orcamento(
    prefixo: str, servicos_catalogo: list[Servico]
) -> list[dict]:
    """Desenha os blocos: Serviços do catálogo (visível) e Custos variáveis (interno)."""
    itens = st.session_state[f"{prefixo}_itens"]
    mapa_srv = {s.id: s for s in servicos_catalogo if s.ativo}

    st.markdown("**1. Serviços contratados (visível para o cliente)**")
    with st.container(border=True):
        if not mapa_srv:
            st.info("Cadastre serviços na página 'Serviços' para selecioná-los aqui.")
        else:
            c1, c2, c3 = st.columns([3, 1, 1.3], vertical_alignment="bottom")
            c1.selectbox(
                "Serviço do catálogo",
                options=list(mapa_srv.keys()),
                format_func=lambda sid: (
                    f"{mapa_srv[sid].nome} — "
                    f"{formatar_moeda(mapa_srv[sid].custo_base)} / "
                    f"{mapa_srv[sid].unidade}"
                ),
                key=f"{prefixo}_srv_sel",
            )
            c2.number_input(
                "Quantidade", min_value=0.5, value=1.0, step=1.0, key=f"{prefixo}_srv_qtd"
            )
            c3.button(
                "➕ Incluir serviço",
                key=f"{prefixo}_add_srv",
                on_click=adicionar_servico_catalogo,
                args=(prefixo, mapa_srv),
                use_container_width=True,
            )
            if st.session_state.get(f"{prefixo}_aviso_srv"):
                st.caption(st.session_state[f"{prefixo}_aviso_srv"])

        for posicao, item in enumerate(itens):
            if item.get("tipo_item", "servico") != "servico":
                continue
            colunas = st.columns([3.5, 1.2, 1.4, 0.5])
            colunas[0].markdown(
                f"<div class='celula-forte'>{texto_seguro(item['descricao'])}</div>",
                unsafe_allow_html=True,
            )
            colunas[1].markdown(
                f"<div class='celula'>{item['quantidade']:g} {texto_seguro(item['unidade'])}</div>",
                unsafe_allow_html=True,
            )
            colunas[2].markdown(
                f"<div class='celula'>{formatar_moeda(item['quantidade'] * item['valor_unitario'])}</div>",
                unsafe_allow_html=True,
            )
            colunas[3].button(
                "🗑",
                key=f"tirar_srv_{prefixo}_{posicao}",
                help="Remover serviço",
                on_click=tirar_item,
                args=(prefixo, posicao),
            )

    st.markdown("**2. Custos variáveis do projeto (interno · diluído no valor final)**")
    with st.container(border=True):
        v1, v2, v3, v4, v5 = st.columns([1.4, 2, 0.9, 1, 1.1])
        v1.selectbox("Categoria", CATEGORIAS_VARIAVEIS, key=f"{prefixo}_var_cat")
        v2.text_input(
            "Descrição",
            placeholder="Ex.: Uber Zona Sul / Viagem Coaraci",
            key=f"{prefixo}_var_desc",
        )
        v3.number_input("Qtd", min_value=0.5, value=1.0, step=1.0, key=f"{prefixo}_var_qtd")
        v4.selectbox("Unidade", list(UNIDADES_SERVICO), key=f"{prefixo}_var_un")
        v5.number_input(
            "Valor unit. (R$)", min_value=0.0, value=0.0, step=5.0, key=f"{prefixo}_var_val"
        )
        st.button(
            "➕ Adicionar custo variável",
            key=f"{prefixo}_add_var",
            on_click=adicionar_custo_variavel,
            args=(prefixo,),
        )
        if st.session_state.get(f"{prefixo}_aviso_var"):
            st.caption(st.session_state[f"{prefixo}_aviso_var"])

        for posicao, item in enumerate(itens):
            if item.get("tipo_item") != "custo_variavel":
                continue
            colunas = st.columns([2.6, 1.4, 1.1, 1.3, 0.5])
            colunas[0].markdown(
                f"<div class='celula'>{texto_seguro(item['descricao'])}</div>",
                unsafe_allow_html=True,
            )
            colunas[1].markdown(
                f"<div class='celula'>{texto_seguro(str(item['categoria']).capitalize())}</div>",
                unsafe_allow_html=True,
            )
            colunas[2].markdown(
                f"<div class='celula'>{item['quantidade']:g} {texto_seguro(item['unidade'])}</div>",
                unsafe_allow_html=True,
            )
            colunas[3].markdown(
                f"<div class='celula'>{formatar_moeda(item['quantidade'] * item['valor_unitario'])}</div>",
                unsafe_allow_html=True,
            )
            colunas[4].button(
                "🗑",
                key=f"tirar_var_{prefixo}_{posicao}",
                help="Remover custo variável",
                on_click=tirar_item,
                args=(prefixo, posicao),
            )

    return itens


def desenhar_resumo_financeiro(itens: list[dict], margem: float) -> None:
    """Exibe o resumo interno de custos fixos, variáveis, margem e valor final."""
    custo_fixo, custo_var, custo_total, valor_final = resumo_lista_itens(itens, margem)
    lucro_estimado = valor_final - custo_total
    st.markdown(
        f"<div class='resumo-financeiro'>"
        f"<div class='linha-resumo'><span>Custos fixos dos serviços</span><span>{formatar_moeda(custo_fixo)}</span></div>"
        f"<div class='linha-resumo'><span>Custos variáveis (deslocamento, alimentação, etc.)</span><span>{formatar_moeda(custo_var)}</span></div>"
        f"<div class='linha-resumo'><span>Custo operacional total</span><span>{formatar_moeda(custo_total)}</span></div>"
        f"<div class='linha-resumo'><span>Margem final ({margem:g}%)</span><span>+ {formatar_moeda(lucro_estimado)}</span></div>"
        f"<div class='linha-total'><span>Valor final para o cliente</span><strong>{formatar_moeda(valor_final)}</strong></div>"
        f"</div>",
        unsafe_allow_html=True,
    )


def construir_itens_model(
    orcamento_id: str, codigos: list[str], itens: list[dict]
) -> list[dict]:
    """Converte as linhas em edição em dicionários validados por ItemCusto."""
    return [
        ItemCusto(
            id=codigo,
            orcamento_id=orcamento_id,
            descricao=item["descricao"],
            categoria=item["categoria"],
            quantidade=item["quantidade"],
            unidade=item["unidade"],
            valor_unitario=item["valor_unitario"],
            tipo_item=item.get("tipo_item", "servico"),
        ).to_dict()
        for codigo, item in zip(codigos, itens)
    ]


# ==============================================================================
# Modais de criação, edição e exclusão lógica
# ==============================================================================

@st.dialog("Novo orçamento", width="large")
def novo_orcamento(
    clientes: list[Cliente], servicos_catalogo: list[Servico]
) -> None:
    """Modal para criar um novo orçamento com serviços e custos variáveis."""
    servico = obter_servico()
    prefixo = "orc"
    st.session_state.setdefault(f"{prefixo}_itens", [])

    opcoes = opcoes_de_clientes(clientes)
    if not opcoes:
        st.warning("Cadastre um cliente antes de criar um orçamento.")
        return

    with st.container(border=True):
        linha1 = st.columns([2, 1, 1])
        linha1[0].selectbox(
            "Cliente",
            options=list(opcoes.keys()),
            format_func=lambda i: opcoes[i],
            key=f"{prefixo}_cliente",
        )
        linha1[1].selectbox("Status", STATUS_OPCOES, key=f"{prefixo}_status")
        margem = linha1[2].number_input(
            "Margem final (%)", min_value=0.0, value=30.0, step=1.0, key=f"{prefixo}_margem"
        )

        linha2 = st.columns([2.2, 1.3])
        descricao = linha2[0].text_input(
            "Descrição do orçamento",
            placeholder="Ex.: Pacote mensal de Reels",
            key=f"{prefixo}_descricao",
        )
        local_servico = linha2[1].text_input(
            "Local / Região do serviço",
            placeholder="Ex.: Zona Sul - Ilhéus / Coaraci",
            key=f"{prefixo}_local",
        )

        linha3 = st.columns(2)
        limite_revisoes = linha3[0].number_input(
            "Alterações inclusas (limite sem custo extra)",
            min_value=0,
            value=3,
            step=1,
            key=f"{prefixo}_rev_lim",
        )
        valor_revisao_extra = linha3[1].number_input(
            "Valor por alteração extra (R$)",
            min_value=0.0,
            value=35.0,
            step=5.0,
            key=f"{prefixo}_rev_val",
        )

    itens = desenhar_itens_orcamento(prefixo, servicos_catalogo)
    desenhar_resumo_financeiro(itens, margem)

    if st.button("Salvar orçamento", type="primary", key=f"{prefixo}_salvar"):
        servicos_selecionados = [i for i in itens if i.get("tipo_item", "servico") == "servico"]
        if not servicos_selecionados:
            st.error("Inclua pelo menos um serviço do catálogo no orçamento.")
            return
        try:
            novo_id = proximos_codigos(servico, "orcamentos", "ORC")[0]
            codigos = proximos_codigos(servico, "itens_custo", "ITM", len(itens))

            modelo_orc = Orcamento(
                id=novo_id,
                cliente_id=st.session_state[f"{prefixo}_cliente"],
                descricao=descricao,
                margem_percentual=margem,
                data_criacao=date.today(),
                status=st.session_state[f"{prefixo}_status"],
                ativo=True,
                limite_revisoes=int(limite_revisoes),
                valor_revisao_extra=float(valor_revisao_extra),
                local_servico=local_servico,
            )
            dados_itens = construir_itens_model(novo_id, codigos, itens)

            servico.inserir("orcamentos", modelo_orc.to_dict())
            servico.inserir_varios("itens_custo", dados_itens)

            st.session_state["aviso"] = f"Orçamento {novo_id} criado!"
            limpar_chaves(f"{prefixo}_")
            st.rerun()
        except ValueError as erro:
            st.error(str(erro))


def preparar_edicao(
    prefixo: str, orcamento: Orcamento, itens_planilha: list[ItemCusto]
) -> None:
    """Inicializa o estado do modal de edição uma única vez por abertura."""
    if st.session_state.get(f"{prefixo}_pronto"):
        return
    status_atual = orcamento.status.capitalize()
    st.session_state[f"{prefixo}_cliente"] = orcamento.cliente_id
    st.session_state[f"{prefixo}_status"] = (
        status_atual if status_atual in STATUS_OPCOES else STATUS_OPCOES[0]
    )
    st.session_state[f"{prefixo}_margem"] = orcamento.margem_percentual
    st.session_state[f"{prefixo}_descricao"] = orcamento.descricao
    st.session_state[f"{prefixo}_local"] = orcamento.local_servico
    st.session_state[f"{prefixo}_rev_lim"] = orcamento.limite_revisoes
    st.session_state[f"{prefixo}_rev_val"] = orcamento.valor_revisao_extra
    st.session_state[f"{prefixo}_itens"] = [
        {
            "descricao": i.descricao,
            "categoria": i.categoria,
            "quantidade": i.quantidade,
            "unidade": i.unidade,
            "valor_unitario": i.valor_unitario,
            "tipo_item": i.tipo_item,
        }
        for i in itens_do_orcamento(orcamento, itens_planilha)
    ]
    st.session_state[f"{prefixo}_pronto"] = True


@st.dialog("Editar orçamento", width="large")
def editar_orcamento(
    orcamento: Orcamento,
    clientes: list[Cliente],
    mapa_clientes: dict[str, Cliente],
    itens_planilha: list[ItemCusto],
    servicos_catalogo: list[Servico],
) -> None:
    """Modal para editar dados, itens e condições de revisão de um orçamento."""
    servico = obter_servico()
    prefixo = f"edit_orc_{orcamento.id}"
    preparar_edicao(prefixo, orcamento, itens_planilha)

    opcoes = opcoes_de_clientes(clientes)
    if orcamento.cliente_id not in opcoes:
        opcoes[orcamento.cliente_id] = nome_do_cliente(mapa_clientes, orcamento.cliente_id)

    with st.container(border=True):
        fixos = st.columns(2)
        fixos[0].text_input("Código", value=orcamento.id, disabled=True)
        fixos[1].text_input(
            "Data de criação",
            value=formatar_data(orcamento.data_criacao),
            disabled=True,
        )
        linha1 = st.columns([2, 1, 1])
        linha1[0].selectbox(
            "Cliente",
            options=list(opcoes.keys()),
            format_func=lambda i: opcoes[i],
            key=f"{prefixo}_cliente",
        )
        linha1[1].selectbox("Status", STATUS_OPCOES, key=f"{prefixo}_status")
        margem = linha1[2].number_input(
            "Margem final (%)", min_value=0.0, step=1.0, key=f"{prefixo}_margem"
        )
        linha2 = st.columns([2.2, 1.3])
        descricao = linha2[0].text_input("Descrição do orçamento", key=f"{prefixo}_descricao")
        local_servico = linha2[1].text_input("Local / Região do serviço", key=f"{prefixo}_local")

        linha3 = st.columns(2)
        limite_revisoes = linha3[0].number_input(
            "Alterações inclusas (limite sem custo extra)",
            min_value=0,
            step=1,
            key=f"{prefixo}_rev_lim",
        )
        valor_revisao_extra = linha3[1].number_input(
            "Valor por alteração extra (R$)",
            min_value=0.0,
            step=5.0,
            key=f"{prefixo}_rev_val",
        )

    itens = desenhar_itens_orcamento(prefixo, servicos_catalogo)
    desenhar_resumo_financeiro(itens, margem)

    if st.button("Salvar alterações", type="primary", key=f"{prefixo}_salvar"):
        servicos_selecionados = [i for i in itens if i.get("tipo_item", "servico") == "servico"]
        if not servicos_selecionados:
            st.error("Deixe pelo menos um serviço no orçamento.")
            return
        try:
            modelo_atualizado = Orcamento(
                id=orcamento.id,
                cliente_id=st.session_state[f"{prefixo}_cliente"],
                descricao=descricao,
                margem_percentual=margem,
                data_criacao=orcamento.data_criacao,
                status=st.session_state[f"{prefixo}_status"],
                ativo=orcamento.ativo,
                limite_revisoes=int(limite_revisoes),
                valor_revisao_extra=float(valor_revisao_extra),
                local_servico=local_servico,
            )
            codigos = proximos_codigos(servico, "itens_custo", "ITM", len(itens))
            dados_itens = construir_itens_model(orcamento.id, codigos, itens)

            servico.atualizar("orcamentos", orcamento.id, modelo_atualizado.to_dict())

            for antigo in itens_do_orcamento(orcamento, itens_planilha):
                dados_antigo = antigo.to_dict()
                dados_antigo["orcamento_id"] = f"{orcamento.id}-removido"
                servico.atualizar("itens_custo", antigo.id, dados_antigo)

            servico.inserir_varios("itens_custo", dados_itens)

            st.session_state["aviso"] = f"Orçamento {orcamento.id} atualizado."
            limpar_chaves(f"{prefixo}_")
            st.rerun()
        except ValueError as erro:
            st.error(str(erro))


@st.dialog("Excluir orçamento")
def confirmar_exclusao(orcamento: Orcamento) -> None:
    """Modal de confirmação para exclusão lógica do orçamento."""
    nome = orcamento.descricao or orcamento.id
    st.markdown(f"Você vai excluir **{nome}**. Ele some da lista, mas fica na planilha.")
    with st.form(f"form_exclusao_orc_{orcamento.id}"):
        palavra = st.text_input(
            "Digite confirmo e aperte Enter", key=f"palavra_orc_{orcamento.id}"
        )
        enviado = st.form_submit_button("Excluir")
    if enviado:
        if palavra.strip().lower() != "confirmo":
            st.error("Digite exatamente: confirmo")
            return
        try:
            inativo = Orcamento(
                id=orcamento.id,
                cliente_id=orcamento.cliente_id,
                descricao=orcamento.descricao,
                margem_percentual=orcamento.margem_percentual,
                data_criacao=orcamento.data_criacao,
                status=orcamento.status,
                ativo=False,
                limite_revisoes=orcamento.limite_revisoes,
                valor_revisao_extra=orcamento.valor_revisao_extra,
                local_servico=orcamento.local_servico,
            )
            obter_servico().atualizar("orcamentos", inativo.id, inativo.to_dict())
            st.session_state["aviso"] = f"Orçamento {orcamento.id} excluído."
            st.rerun()
        except ValueError as erro:
            st.error(str(erro))


# ==============================================================================
# Componentes da interface
# ==============================================================================

def desenhar_cabecalho(
    clientes: list[Cliente], servicos_catalogo: list[Servico]
) -> None:
    """Renderiza título da página e botão de novo orçamento."""
    esquerda, direita = st.columns([4, 1])
    with esquerda:
        desenhar_cabecalho_pagina(
            "Gestão social",
            "Orçamentos",
            "Combine serviços, custos variáveis, revisões e margem final.",
        )
    with direita:
        if st.button("➕ Novo orçamento", use_container_width=True):
            limpar_chaves("orc_")
            novo_orcamento(clientes, servicos_catalogo)


def desenhar_linha(
    orcamento: Orcamento,
    indice: int,
    mapa_clientes: dict[str, Cliente],
    itens: list[ItemCusto],
    clientes: list[Cliente],
    servicos_catalogo: list[Servico],
) -> None:
    """Renderiza uma linha da listagem de orçamentos."""
    nome, cliente, data, valor, status, acoes = st.columns(
        COLUNAS_ORCAMENTOS, vertical_alignment="center"
    )
    nome_cliente = nome_do_cliente(mapa_clientes, orcamento.cliente_id)
    nome.markdown(
        f"<div class='celula-nome'>{texto_seguro(orcamento.descricao)}"
        f"<div class='celula-sub'>{texto_seguro(orcamento.id)}</div></div>",
        unsafe_allow_html=True,
    )
    cliente.markdown(
        f"<div class='celula'>{texto_seguro(nome_cliente)}</div>",
        unsafe_allow_html=True,
    )
    data.markdown(
        f"<div class='celula'>{formatar_data(orcamento.data_criacao)}</div>",
        unsafe_allow_html=True,
    )
    valor.markdown(
        f"<div class='celula-forte'>{formatar_moeda(calcular_valor(orcamento, itens))}</div>",
        unsafe_allow_html=True,
    )
    status.markdown(
        f"<div class='celula'>{etiqueta_status(orcamento.status)}</div>",
        unsafe_allow_html=True,
    )
    with acoes:
        baixar, editar, excluir = st.columns(3)
        baixar.download_button(
            "⬇",
            data=lambda orc=orcamento, its=itens, nome_cli=nome_cliente: gerar_pdf_orcamento(
                orc, its, nome_cli
            ),
            file_name=f"orcamento_{orcamento.id}.pdf",
            mime="application/pdf",
            key=f"baixar_{indice}",
            help="Baixar proposta em PDF",
            on_click="ignore",
        )
        if editar.button("✏️", key=f"editar_{indice}", help="Editar registro"):
            limpar_chaves(f"edit_orc_{orcamento.id}_")
            editar_orcamento(
                orcamento, clientes, mapa_clientes, itens, servicos_catalogo
            )
        if excluir.button("🗑", key=f"excluir_{indice}", help="Excluir registro"):
            confirmar_exclusao(orcamento)


def desenhar_lista(
    orcamentos: list[Orcamento],
    mapa_clientes: dict[str, Cliente],
    itens: list[ItemCusto],
    clientes: list[Cliente],
    servicos_catalogo: list[Servico],
) -> None:
    """Renderiza o card com busca, refresh e tabela de orçamentos."""
    with st.container(border=True):
        titulo, btn_atualizar, campo_busca = st.columns(
            [2.7, 0.3, 2], vertical_alignment="center"
        )
        titulo.markdown("**Todos os orçamentos**")
        if btn_atualizar.button(
            "",
            icon=":material/refresh:",
            key="atualizar_lista_orcamentos",
            help="Atualizar lista",
        ):
            limpar_cache()
            st.rerun()
        busca = campo_busca.text_input(
            "Buscar", placeholder="Buscar registros", label_visibility="collapsed"
        )
        desenhar_cabecalho_tabela(COLUNAS_ORCAMENTOS, ROTULOS_ORCAMENTOS)
        ativos = [o for o in orcamentos if o.ativo]
        encontrados = filtrar(ativos, busca, mapa_clientes)
        if not encontrados:
            st.markdown(
                "<div class='vazio'>Nenhum orçamento ainda.</div>",
                unsafe_allow_html=True,
            )
        for indice, orcamento in enumerate(encontrados):
            desenhar_linha(
                orcamento, indice, mapa_clientes, itens, clientes, servicos_catalogo
            )


# ==============================================================================
# Ponto de entrada
# ==============================================================================

def main() -> None:
    """Monta a página de orçamentos."""
    servico = obter_servico()
    exigir_login(servico)

    aplicar_css_pagina()
    st.markdown(CSS_ORCAMENTOS, unsafe_allow_html=True)

    if "aviso" in st.session_state:
        st.success(st.session_state.pop("aviso"))

    orcamentos = carregar_orcamentos(servico)
    itens = carregar_itens(servico)
    clientes = carregar_clientes(servico)
    servicos_catalogo = carregar_servicos(servico)
    mapa_clientes = {c.id: c for c in clientes}

    desenhar_cabecalho(clientes, servicos_catalogo)
    desenhar_lista(orcamentos, mapa_clientes, itens, clientes, servicos_catalogo)
    st.caption("SofiM · Gestão para quem transforma.")


main()
