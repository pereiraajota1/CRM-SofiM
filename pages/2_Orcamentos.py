"""Página de orçamentos do CRM SofiM: serviços, custos variáveis, margem final e PDF."""

import html
from datetime import date

import streamlit as st
from fpdf import FPDF

from crm_sofim.models.item_custo import ItemCusto
from crm_sofim.models.orcamento import Orcamento
from crm_sofim.services.auth_service import exigir_login
from crm_sofim.services.sheets_service import SheetsService
from crm_sofim.ui.tema import aplicar_tema

aplicar_tema()

CSS_ORCAMENTOS = """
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
.cabecalho-tabela div:last-child { flex: 0 0 110px; }
.celula { padding: 10px 0; font-size: 15px; color: #1d1d1f; }
.celula-forte { padding: 10px 0; font-size: 15px; color: #1d1d1f; font-weight: 600; }
.celula-nome { padding: 6px 0; font-size: 15px; color: #1d1d1f; font-weight: 600; line-height: 1.2; }
.celula-codigo { font-size: 12px; color: #6e6e73; font-weight: 400; }
.etiqueta {
    display: inline-block; padding: 3px 10px; border-radius: 9999px;
    font-size: 12px; font-weight: 500;
}
.etiqueta-rascunho { background: #f0f0f3; color: #6e6e73; }
.etiqueta-enviado { background: #fff4d6; color: #8a6100; }
.etiqueta-aprovado { background: #e3f4e6; color: #1f7a3a; }
.etiqueta-recusado { background: #fde8e8; color: #b42318; }
.vazio { color: #6e6e73; padding: 24px 16px; }
.resumo-financeiro {
    background: #f5f5f7; border-radius: 14px; padding: 16px 20px;
    font-size: 14px; color: #6e6e73; margin: 12px 0 16px 0;
}
.resumo-financeiro .linha-resumo {
    display: flex; justify-content: space-between; margin-bottom: 6px;
}
.resumo-financeiro .linha-total {
    display: flex; justify-content: space-between; align-items: center;
    border-top: 1px solid #e0e0e0; padding-top: 10px; margin-top: 8px;
    font-size: 16px; color: #1d1d1f;
}
.resumo-financeiro .linha-total strong { font-size: 22px; color: #0066cc; }
[class*="st-key-baixar_"] button, [class*="st-key-editar_"] button,
[class*="st-key-excluir_"] button, [class*="st-key-tirar_"] button {
    background: transparent; border: none; padding: 4px 8px;
    min-height: 0; border-radius: 8px;
}
[class*="st-key-baixar_"] button:hover, [class*="st-key-editar_"] button:hover,
[class*="st-key-excluir_"] button:hover, [class*="st-key-tirar_"] button:hover {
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
UNIDADES = ["serviço", "hora", "dia", "unidade", "km"]


@st.cache_resource
def obter_servico() -> SheetsService:
    """Abre a conexão com a planilha uma vez só e reaproveita."""
    return SheetsService()


def proximos_codigos(
    servico: SheetsService, aba: str, prefixo: str, quantidade: int = 1
) -> list[str]:
    numeros = []
    for registro in servico.listar(aba):
        partes = str(registro.get("id", "")).split("-")
        if len(partes) == 2 and partes[1].isdigit():
            numeros.append(int(partes[1]))
    inicio = max(numeros, default=0) + 1
    return [f"{prefixo}-{n:03d}" for n in range(inicio, inicio + quantidade)]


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


def formatar_data(valor: object) -> str:
    texto = str(valor).strip() if valor is not None else ""
    if not texto:
        return "—"
    try:
        return date.fromisoformat(texto[:10]).strftime("%d/%m/%Y")
    except ValueError:
        return html.escape(texto)


def esta_ativo(registro: dict) -> bool:
    return str(registro.get("ativo", True)).strip().lower() not in (
        "false",
        "0",
        "não",
        "nao",
    )


def itens_do_orcamento(orcamento: dict, itens: list) -> list:
    id_orcamento = str(orcamento.get("id"))
    return [i for i in itens if str(i.get("orcamento_id")) == id_orcamento]


def calcular_totais_orcamento(orcamento: dict, itens: list) -> tuple[float, float, float]:
    """Devolve (custo_fixo_servicos, custo_variavel, valor_final_com_margem)."""
    itens_orc = itens_do_orcamento(orcamento, itens)
    custo_servicos = sum(
        para_numero(i.get("quantidade")) * para_numero(i.get("valor_unitario"))
        for i in itens_orc
        if str(i.get("tipo_item", "servico")).strip().lower() != "custo_variavel"
    )
    custo_variaveis = sum(
        para_numero(i.get("quantidade")) * para_numero(i.get("valor_unitario"))
        for i in itens_orc
        if str(i.get("tipo_item", "")).strip().lower() == "custo_variavel"
    )
    custo_total = custo_servicos + custo_variaveis
    margem = para_numero(orcamento.get("margem_percentual"))
    total_final = custo_total * (1 + margem / 100)
    return custo_servicos, custo_variaveis, total_final


def calcular_valor(orcamento: dict, itens: list) -> float:
    return calcular_totais_orcamento(orcamento, itens)[2]


def etiqueta_status(status: object) -> str:
    texto = str(status).strip() if status is not None else ""
    classe = STATUS_CLASSE.get(texto.lower(), "etiqueta-rascunho")
    return f"<span class='etiqueta {classe}'>{texto_seguro(texto.capitalize())}</span>"


def filtrar(orcamentos: list, busca: str, nomes: dict) -> list:
    termo = busca.strip().lower()
    if not termo:
        return orcamentos
    return [
        o
        for o in orcamentos
        if termo in str(o.get("descricao", "")).lower()
        or termo in str(o.get("id", "")).lower()
        or termo in nomes.get(str(o.get("cliente_id")), "").lower()
    ]


def limpar_chaves(prefixo: str) -> None:
    for chave in list(st.session_state.keys()):
        if chave.startswith(prefixo):
            del st.session_state[chave]


def resumo_lista_itens(itens: list, margem: float) -> tuple[float, float, float, float]:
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


def adicionar_servico_catalogo(prefixo: str, mapa_servicos: dict) -> None:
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
            "descricao": texto_puro(srv.get("nome")),
            "categoria": "serviço",
            "quantidade": qtd,
            "unidade": texto_puro(srv.get("unidade")) or "serviço",
            "valor_unitario": para_numero(srv.get("custo_base")),
            "tipo_item": "servico",
        }
    )
    st.session_state[f"{prefixo}_aviso_srv"] = ""
    st.session_state[f"{prefixo}_srv_qtd"] = 1.0


def adicionar_custo_variavel(prefixo: str) -> None:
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
    st.session_state[f"{prefixo}_itens"].pop(posicao)


def texto_pdf(valor: object) -> str:
    texto = str(valor).strip() if valor is not None else ""
    return texto.encode("latin-1", "replace").decode("latin-1")


def gerar_pdf(orcamento: dict, itens: list, nome_cliente: str) -> bytes:
    """Gera o PDF limpo do cliente: dilui custos variáveis nos serviços e exibe política de revisões."""
    itens_orc = itens_do_orcamento(orcamento, itens)
    servicos_orc = [
        i for i in itens_orc
        if str(i.get("tipo_item", "servico")).strip().lower() != "custo_variavel"
    ]
    custo_servicos, custo_variaveis, total_final = calcular_totais_orcamento(orcamento, itens)

    # Fator que dilui custos variáveis + margem proporcionalmente sobre os serviços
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
        texto_pdf(f"Proposta Comercial · {orcamento.get('id', '')}"),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(2)

    dados = [
        ("Projeto", orcamento.get("descricao")),
        ("Cliente", nome_cliente),
        ("Local", orcamento.get("local_servico") or "A definir"),
        ("Data", formatar_data(orcamento.get("data_criacao"))),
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
        quantidade = para_numero(item.get("quantidade"))
        custo_item = quantidade * para_numero(item.get("valor_unitario"))
        valor_cliente_item = custo_item * fator_diluicao
        pdf.cell(larguras[0], 8, texto_pdf(item.get("descricao"))[:46])
        pdf.cell(larguras[1], 8, f"{quantidade:g}")
        pdf.cell(larguras[2], 8, texto_pdf(item.get("unidade"))[:12])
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

    limite_rev = int(float(orcamento.get("limite_revisoes") or 3))
    valor_extra = para_numero(orcamento.get("valor_revisao_extra"))
    pdf.set_fill_color(245, 245, 247)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(29, 29, 31)
    pdf.cell(0, 8, texto_pdf("Condições de Revisão e Alterações"), fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(110, 110, 115)
    texto_rev = (
        f"Este orçamento contempla até {limite_rev} rodada(s) de alterações/revisões sem custo adicional. "
        f"A partir da {limite_rev + 1}ª solicitação de alteração, será cobrado o valor adicional de "
        f"{formatar_moeda(valor_extra)} por revisão extra."
    )
    pdf.multi_cell(0, 6, texto_pdf(texto_rev))
    return bytes(pdf.output())


def desenhar_itens_orcamento(prefixo: str, servicos_catalogo: list) -> list:
    """Desenha os dois blocos: Serviços do catálogo (visível) e Custos variáveis (interno)."""
    itens = st.session_state[f"{prefixo}_itens"]
    ativos_srv = [s for s in servicos_catalogo if esta_ativo(s)]
    mapa_srv = {str(s.get("id")): s for s in ativos_srv}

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
                    f"{mapa_srv[sid].get('nome')} — "
                    f"{formatar_moeda(para_numero(mapa_srv[sid].get('custo_base')))} / "
                    f"{mapa_srv[sid].get('unidade')}"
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
        v4.selectbox("Unidade", UNIDADES, key=f"{prefixo}_var_un")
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


def desenhar_resumo_financeiro(itens: list, margem: float) -> None:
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


def opcoes_de_clientes(clientes: list) -> dict:
    return {
        str(c.get("id")): str(c.get("nome_empresa") or c.get("id"))
        for c in clientes
        if esta_ativo(c)
    }


def construir_itens_model(
    orcamento_id: str, codigos: list[str], itens: list[dict]
) -> list[dict]:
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


@st.dialog("Novo orçamento", width="large")
def novo_orcamento(clientes: list, servicos_catalogo: list) -> None:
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
            limpar_chaves(prefixo)
            st.rerun()
        except ValueError as erro:
            st.error(str(erro))


def preparar_edicao(prefixo: str, orcamento: dict, itens_planilha: list) -> None:
    if st.session_state.get(f"{prefixo}_pronto"):
        return
    status_atual = texto_puro(orcamento.get("status")).capitalize()
    st.session_state[f"{prefixo}_cliente"] = str(orcamento.get("cliente_id"))
    st.session_state[f"{prefixo}_status"] = (
        status_atual if status_atual in STATUS_OPCOES else STATUS_OPCOES[0]
    )
    st.session_state[f"{prefixo}_margem"] = para_numero(orcamento.get("margem_percentual"))
    st.session_state[f"{prefixo}_descricao"] = texto_puro(orcamento.get("descricao"))
    st.session_state[f"{prefixo}_local"] = texto_puro(orcamento.get("local_servico"))
    st.session_state[f"{prefixo}_rev_lim"] = int(float(orcamento.get("limite_revisoes") or 3))
    st.session_state[f"{prefixo}_rev_val"] = para_numero(orcamento.get("valor_revisao_extra"))
    st.session_state[f"{prefixo}_itens"] = [
        {
            "descricao": texto_puro(i.get("descricao")),
            "categoria": texto_puro(i.get("categoria")) or "serviço",
            "quantidade": para_numero(i.get("quantidade")),
            "unidade": texto_puro(i.get("unidade")) or "serviço",
            "valor_unitario": para_numero(i.get("valor_unitario")),
            "tipo_item": texto_puro(i.get("tipo_item")) or "servico",
        }
        for i in itens_do_orcamento(orcamento, itens_planilha)
    ]
    st.session_state[f"{prefixo}_pronto"] = True


@st.dialog("Editar orçamento", width="large")
def editar_orcamento(
    orcamento: dict, clientes: list, itens_planilha: list, servicos_catalogo: list
) -> None:
    servico = obter_servico()
    id_orcamento = str(orcamento.get("id"))
    prefixo = f"edit_orc_{id_orcamento}"
    preparar_edicao(prefixo, orcamento, itens_planilha)

    opcoes = opcoes_de_clientes(clientes)
    cliente_atual = str(orcamento.get("cliente_id"))
    if cliente_atual not in opcoes:
        opcoes[cliente_atual] = cliente_atual

    with st.container(border=True):
        fixos = st.columns(2)
        fixos[0].text_input("Código", value=id_orcamento, disabled=True)
        fixos[1].text_input(
            "Data de criação",
            value=formatar_data(orcamento.get("data_criacao")),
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
            modelo_atual = Orcamento.from_dict(orcamento)
            modelo_atualizado = Orcamento(
                id=modelo_atual.id,
                cliente_id=st.session_state[f"{prefixo}_cliente"],
                descricao=descricao,
                margem_percentual=margem,
                data_criacao=modelo_atual.data_criacao,
                status=st.session_state[f"{prefixo}_status"],
                ativo=modelo_atual.ativo,
                limite_revisoes=int(limite_revisoes),
                valor_revisao_extra=float(valor_revisao_extra),
                local_servico=local_servico,
            )
            codigos = proximos_codigos(servico, "itens_custo", "ITM", len(itens))
            dados_itens = construir_itens_model(id_orcamento, codigos, itens)

            servico.atualizar("orcamentos", id_orcamento, modelo_atualizado.to_dict())

            for antigo in itens_do_orcamento(orcamento, itens_planilha):
                dados_antigo = dict(antigo)
                dados_antigo["orcamento_id"] = f"{id_orcamento}-removido"
                servico.atualizar("itens_custo", antigo["id"], dados_antigo)

            servico.inserir_varios("itens_custo", dados_itens)

            st.session_state["aviso"] = f"Orçamento {id_orcamento} atualizado."
            limpar_chaves(prefixo)
            st.rerun()
        except ValueError as erro:
            st.error(str(erro))


@st.dialog("Excluir orçamento")
def confirmar_exclusao(orcamento: dict) -> None:
    id_orcamento = str(orcamento.get("id"))
    nome = orcamento.get("descricao") or id_orcamento
    st.markdown(f"Você vai excluir **{nome}**. Ele some da lista, mas fica na planilha.")
    with st.form(f"form_exclusao_orc_{id_orcamento}"):
        palavra = st.text_input(
            "Digite confirmo e aperte Enter", key=f"palavra_orc_{id_orcamento}"
        )
        enviado = st.form_submit_button("Excluir")
    if enviado:
        if palavra.strip().lower() != "confirmo":
            st.error("Digite exatamente: confirmo")
            return
        try:
            dados = dict(orcamento)
            dados["ativo"] = False
            obter_servico().atualizar("orcamentos", id_orcamento, dados)
            st.session_state["aviso"] = f"Orçamento {id_orcamento} excluído."
            st.rerun()
        except ValueError as erro:
            st.error(str(erro))


def desenhar_cabecalho(clientes: list, servicos_catalogo: list) -> None:
    esquerda, direita = st.columns([4, 1])
    with esquerda:
        st.markdown(
            "<div class='cabecalho-pagina'><div class='sobretitulo'>"
            "Gestão social</div><h1>Orçamentos</h1>"
            "<p>Combine serviços, custos variáveis, revisões e margem final.</p>"
            "</div>",
            unsafe_allow_html=True,
        )
    with direita:
        if st.button("➕ Novo orçamento", use_container_width=True):
            limpar_chaves("orc")
            novo_orcamento(clientes, servicos_catalogo)


def desenhar_linha(
    orcamento: dict,
    indice: int,
    nomes: dict,
    itens: list,
    clientes: list,
    servicos_catalogo: list,
) -> None:
    nome, cliente, data, valor, status, acoes = st.columns([1.3, 1, 0.8, 0.8, 0.8, 0.9])
    nome_cliente = nomes.get(str(orcamento.get("cliente_id")), "")
    nome.markdown(
        f"<div class='celula-nome'>{texto_seguro(orcamento.get('descricao'))}"
        f"<div class='celula-codigo'>{texto_seguro(orcamento.get('id'))}</div></div>",
        unsafe_allow_html=True,
    )
    cliente.markdown(
        f"<div class='celula'>{texto_seguro(nome_cliente)}</div>",
        unsafe_allow_html=True,
    )
    data.markdown(
        f"<div class='celula'>{formatar_data(orcamento.get('data_criacao'))}</div>",
        unsafe_allow_html=True,
    )
    valor.markdown(
        f"<div class='celula-forte'>{formatar_moeda(calcular_valor(orcamento, itens))}</div>",
        unsafe_allow_html=True,
    )
    status.markdown(
        f"<div class='celula'>{etiqueta_status(orcamento.get('status'))}</div>",
        unsafe_allow_html=True,
    )
    with acoes:
        baixar, editar, excluir = st.columns(3)
        baixar.download_button(
            "⬇",
            data=lambda orc=orcamento, its=itens, nome_cli=nome_cliente: gerar_pdf(
                orc, its, nome_cli
            ),
            file_name=f"orcamento_{orcamento.get('id', indice)}.pdf",
            mime="application/pdf",
            key=f"baixar_{indice}",
            help="Baixar proposta em PDF",
            on_click="ignore",
        )
        if editar.button("✏️", key=f"editar_{indice}", help="Editar registro"):
            limpar_chaves(f"edit_orc_{orcamento.get('id')}")
            editar_orcamento(orcamento, clientes, itens, servicos_catalogo)
        if excluir.button("🗑", key=f"excluir_{indice}", help="Excluir registro"):
            confirmar_exclusao(orcamento)


def desenhar_lista(
    orcamentos: list, nomes: dict, itens: list, clientes: list, servicos_catalogo: list
) -> None:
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
            st.cache_data.clear()
            st.rerun()
        busca = campo_busca.text_input(
            "Buscar", placeholder="Buscar registros", label_visibility="collapsed"
        )
        st.markdown(
            "<div class='cabecalho-tabela'><div>Orçamento</div><div>Cliente</div>"
            "<div>Data</div><div>Valor</div><div>Status</div><div></div></div>",
            unsafe_allow_html=True,
        )
        ativos = [o for o in orcamentos if esta_ativo(o)]
        encontrados = filtrar(ativos, busca, nomes)
        if not encontrados:
            st.markdown(
                "<div class='vazio'>Nenhum orçamento ainda.</div>",
                unsafe_allow_html=True,
            )
        for indice, orcamento in enumerate(encontrados):
            desenhar_linha(orcamento, indice, nomes, itens, clientes, servicos_catalogo)


def main() -> None:
    servico = obter_servico()
    exigir_login(servico)

    st.markdown(CSS_ORCAMENTOS, unsafe_allow_html=True)

    if "aviso" in st.session_state:
        st.success(st.session_state.pop("aviso"))
    orcamentos = servico.listar("orcamentos")
    itens = servico.listar("itens_custo")
    clientes = servico.listar("clientes")
    servicos_catalogo = servico.listar("servicos")
    nomes = {str(c.get("id")): str(c.get("nome_empresa") or "") for c in clientes}
    desenhar_cabecalho(clientes, servicos_catalogo)
    desenhar_lista(orcamentos, nomes, itens, clientes, servicos_catalogo)
    st.caption("SofiM · Gestão para quem transforma.")


main()
