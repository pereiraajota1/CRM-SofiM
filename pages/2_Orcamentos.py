"""Página de orçamentos do CRM SofiM: lista, cadastro, edição, exclusão e PDF."""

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
.total-orcamento {
    background: #f5f5f7; border-radius: 14px; padding: 14px 18px;
    font-size: 15px; color: #6e6e73; margin: 8px 0 16px 0;
}
.total-orcamento strong { color: #1d1d1f; font-size: 22px; margin-left: 8px; }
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
    "recusado": "etiqueta-recusado",
}
STATUS_OPCOES = ["Rascunho", "Enviado", "Aprovado", "Recusado"]
CATEGORIAS = ["Mão de obra", "Material", "Deslocamento", "Adicional", "Outros"]
UNIDADES = ["hora", "dia", "unidade", "km", "serviço"]


@st.cache_resource
def obter_servico() -> SheetsService:
    """Abre a conexão com a planilha uma vez só e reaproveita."""
    return SheetsService()


def proximos_codigos(
    servico: SheetsService, aba: str, prefixo: str, quantidade: int = 1
) -> list[str]:
    """Gera vários códigos em sequência, lendo a aba uma vez só."""
    numeros = []
    for registro in servico.listar(aba):
        partes = str(registro.get("id", "")).split("-")
        if len(partes) == 2 and partes[1].isdigit():
            numeros.append(int(partes[1]))
    inicio = max(numeros, default=0) + 1
    return [f"{prefixo}-{n:03d}" for n in range(inicio, inicio + quantidade)]


def texto_seguro(valor: object) -> str:
    """Escapa o texto para HTML e troca valor vazio por um traço."""
    texto = str(valor).strip() if valor is not None else ""
    return html.escape(texto) if texto else "—"


def texto_puro(valor: object) -> str:
    """Devolve o valor como texto simples, sem o 'None' de campos vazios."""
    return "" if valor is None else str(valor).strip()


def para_numero(valor: object) -> float:
    """Converte texto da planilha em número, aceitando vírgula como decimal."""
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
    """Formata como moeda brasileira, por exemplo R$ 2.460,00."""
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def formatar_data(valor: object) -> str:
    """Mostra a data como dd/mm/aaaa, aceitando aaaa-mm-dd ou já formatada."""
    texto = str(valor).strip() if valor is not None else ""
    if not texto:
        return "—"
    try:
        return date.fromisoformat(texto[:10]).strftime("%d/%m/%Y")
    except ValueError:
        return html.escape(texto)


def esta_ativo(registro: dict) -> bool:
    """Diz se o registro está ativo; sem valor na planilha conta como ativo."""
    return str(registro.get("ativo", True)).strip().lower() not in (
        "false",
        "0",
        "não",
        "nao",
    )


def itens_do_orcamento(orcamento: dict, itens: list) -> list:
    """Devolve só os itens de custo que pertencem a este orçamento."""
    id_orcamento = str(orcamento.get("id"))
    return [i for i in itens if str(i.get("orcamento_id")) == id_orcamento]


def calcular_valor(orcamento: dict, itens: list) -> float:
    """Soma quantidade x valor unitário dos itens e aplica a margem percentual."""
    custo = sum(
        para_numero(i.get("quantidade")) * para_numero(i.get("valor_unitario"))
        for i in itens_do_orcamento(orcamento, itens)
    )
    margem = para_numero(orcamento.get("margem_percentual"))
    return custo * (1 + margem / 100)


def etiqueta_status(status: object) -> str:
    """Devolve o HTML da etiqueta colorida do status."""
    texto = str(status).strip() if status is not None else ""
    classe = STATUS_CLASSE.get(texto.lower(), "etiqueta-rascunho")
    return f"<span class='etiqueta {classe}'>{texto_seguro(texto.capitalize())}</span>"


def filtrar(orcamentos: list, busca: str, nomes: dict) -> list:
    """Mantém só os orçamentos cuja descrição, código ou cliente contém a busca."""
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
    """Apaga do session_state todas as chaves que começam com o prefixo."""
    for chave in list(st.session_state.keys()):
        if chave.startswith(prefixo):
            del st.session_state[chave]


def total_dos_itens(itens: list, margem: float) -> float:
    """Calcula o valor final de uma lista de itens ainda não salva."""
    custo = sum(i["quantidade"] * i["valor_unitario"] for i in itens)
    return custo * (1 + margem / 100)


def zerar_campos_item(prefixo: str) -> None:
    """Devolve os campos de item ao valor inicial, depois de adicionar."""
    st.session_state[f"{prefixo}_item_desc"] = ""
    st.session_state[f"{prefixo}_item_cat"] = CATEGORIAS[0]
    st.session_state[f"{prefixo}_item_qtd"] = 1.0
    st.session_state[f"{prefixo}_item_un"] = UNIDADES[0]
    st.session_state[f"{prefixo}_item_val"] = 0.0


def adicionar_item(prefixo: str) -> None:
    """Roda no clique do botão: guarda o item na lista e zera os campos."""
    descricao = st.session_state.get(f"{prefixo}_item_desc", "").strip()
    quantidade = st.session_state.get(f"{prefixo}_item_qtd", 0.0)
    if not descricao:
        st.session_state[f"{prefixo}_aviso_item"] = (
            "Descreva o item antes de adicionar."
        )
        return
    if quantidade <= 0:
        st.session_state[f"{prefixo}_aviso_item"] = (
            "A quantidade deve ser maior que zero."
        )
        return
    st.session_state[f"{prefixo}_itens"].append(
        {
            "descricao": descricao,
            "categoria": st.session_state[f"{prefixo}_item_cat"],
            "quantidade": quantidade,
            "unidade": st.session_state[f"{prefixo}_item_un"],
            "valor_unitario": st.session_state[f"{prefixo}_item_val"],
        }
    )
    st.session_state[f"{prefixo}_aviso_item"] = ""
    zerar_campos_item(prefixo)


def tirar_item(prefixo: str, posicao: int) -> None:
    """Roda no clique da lixeira: tira o item da lista."""
    st.session_state[f"{prefixo}_itens"].pop(posicao)


def texto_pdf(valor: object) -> str:
    """Deixa o texto seguro para a fonte do PDF, trocando o que não cabe por ?."""
    texto = str(valor).strip() if valor is not None else ""
    return texto.encode("latin-1", "replace").decode("latin-1")


def gerar_pdf(orcamento: dict, itens: list, nome_cliente: str) -> bytes:
    """Monta o PDF do orçamento: cabeçalho, dados, tabela de itens e total."""
    itens_orc = itens_do_orcamento(orcamento, itens)
    margem = para_numero(orcamento.get("margem_percentual"))
    custo = sum(
        para_numero(i.get("quantidade")) * para_numero(i.get("valor_unitario"))
        for i in itens_orc
    )
    total = custo * (1 + margem / 100)

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 22)
    pdf.set_text_color(29, 29, 31)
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
        texto_pdf(f"Orçamento {orcamento.get('id', '')}"),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(2)

    dados = [
        ("Descrição", orcamento.get("descricao")),
        ("Cliente", nome_cliente),
        ("Data", formatar_data(orcamento.get("data_criacao"))),
        ("Status", str(orcamento.get("status", "")).capitalize()),
    ]
    for rotulo, valor in dados:
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(110, 110, 115)
        pdf.cell(35, 7, texto_pdf(rotulo))
        pdf.set_font("Helvetica", "", 11)
        pdf.set_text_color(29, 29, 31)
        pdf.cell(0, 7, texto_pdf(valor), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)

    larguras = (70, 32, 28, 26, 34)
    cabecalhos = ("Item", "Categoria", "Qtd", "Unid.", "Subtotal")
    pdf.set_fill_color(245, 245, 247)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(110, 110, 115)
    for largura, titulo in zip(larguras, cabecalhos):
        pdf.cell(largura, 9, titulo, fill=True)
    pdf.ln()

    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(29, 29, 31)
    for item in itens_orc:
        quantidade = para_numero(item.get("quantidade"))
        subtotal = quantidade * para_numero(item.get("valor_unitario"))
        pdf.cell(larguras[0], 8, texto_pdf(item.get("descricao"))[:38])
        pdf.cell(larguras[1], 8, texto_pdf(item.get("categoria"))[:16])
        pdf.cell(larguras[2], 8, f"{quantidade:g}")
        pdf.cell(larguras[3], 8, texto_pdf(item.get("unidade"))[:10])
        pdf.cell(larguras[4], 8, formatar_moeda(subtotal), align="R")
        pdf.ln()
    if not itens_orc:
        pdf.cell(0, 8, texto_pdf("Nenhum item de custo neste orçamento."))
        pdf.ln()
    pdf.ln(4)

    largura_rotulo = sum(larguras[:4])
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(largura_rotulo, 7, "Custo dos itens", align="R")
    pdf.cell(larguras[4], 7, formatar_moeda(custo), align="R")
    pdf.ln()
    pdf.cell(largura_rotulo, 7, f"Margem ({margem:g}%)", align="R")
    pdf.cell(larguras[4], 7, formatar_moeda(total - custo), align="R")
    pdf.ln()
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(largura_rotulo, 10, "Total", align="R")
    pdf.cell(larguras[4], 10, formatar_moeda(total), align="R")
    pdf.ln()
    return bytes(pdf.output())


def desenhar_itens(prefixo: str) -> list:
    """Desenha os campos de item, a lista que desce e devolve a lista de itens."""
    itens = st.session_state[f"{prefixo}_itens"]

    st.markdown("**Itens de custo**")
    with st.container(border=True):
        linha_item = st.columns([2, 1.3, 1, 1, 1.2])
        linha_item[0].text_input("Item", key=f"{prefixo}_item_desc")
        linha_item[1].selectbox("Categoria", CATEGORIAS, key=f"{prefixo}_item_cat")
        linha_item[2].number_input(
            "Quantidade", min_value=0.0, value=1.0, step=1.0, key=f"{prefixo}_item_qtd"
        )
        linha_item[3].selectbox("Unidade", UNIDADES, key=f"{prefixo}_item_un")
        linha_item[4].number_input(
            "Valor unit. (R$)",
            min_value=0.0,
            value=0.0,
            step=10.0,
            key=f"{prefixo}_item_val",
        )
        st.button(
            "➕ Adicionar item",
            key=f"{prefixo}_adicionar",
            on_click=adicionar_item,
            args=(prefixo,),
        )
        if st.session_state.get(f"{prefixo}_aviso_item"):
            st.caption(st.session_state[f"{prefixo}_aviso_item"])

    for posicao, item in enumerate(itens):
        colunas = st.columns([3, 1.4, 1.2, 1.4, 0.5])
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
            f"<div class='celula-forte'>{formatar_moeda(item['quantidade'] * item['valor_unitario'])}</div>",
            unsafe_allow_html=True,
        )
        colunas[4].button(
            "🗑",
            key=f"tirar_{prefixo}_{posicao}",
            help="Tirar item",
            on_click=tirar_item,
            args=(prefixo, posicao),
        )
    return itens


def opcoes_de_clientes(clientes: list) -> dict:
    """Monta o dicionário id -> nome para o campo de escolher cliente."""
    return {
        str(c.get("id")): str(c.get("nome_empresa") or c.get("id"))
        for c in clientes
        if esta_ativo(c)
    }


def construir_itens_model(
    orcamento_id: str, codigos: list[str], itens: list[dict]
) -> list[dict]:
    """Valida e converte os itens para o formato de dicionário do Google Sheets."""
    return [
        ItemCusto(
            id=codigo,
            orcamento_id=orcamento_id,
            descricao=item["descricao"],
            categoria=item["categoria"],
            quantidade=item["quantidade"],
            unidade=item["unidade"],
            valor_unitario=item["valor_unitario"],
        ).to_dict()
        for codigo, item in zip(codigos, itens)
    ]


@st.dialog("Novo orçamento", width="large")
def novo_orcamento(clientes: list) -> None:
    """Abre a janela de cadastro, com itens de custo e valor total na hora."""
    servico = obter_servico()
    prefixo = "orc"
    st.session_state.setdefault(f"{prefixo}_itens", [])

    opcoes = opcoes_de_clientes(clientes)
    if not opcoes:
        st.warning("Cadastre um cliente antes de criar um orçamento.")
        return

    with st.container(border=True):
        linha1 = st.columns(3)
        linha1[0].selectbox(
            "Cliente",
            options=list(opcoes.keys()),
            format_func=lambda i: opcoes[i],
            key=f"{prefixo}_cliente",
        )
        linha1[1].selectbox("Status", STATUS_OPCOES, key=f"{prefixo}_status")
        margem = linha1[2].number_input(
            "Margem (%)", min_value=0.0, value=30.0, step=1.0, key=f"{prefixo}_margem"
        )
        descricao = st.text_input("Descrição do orçamento", key=f"{prefixo}_descricao")

    itens = desenhar_itens(prefixo)

    st.markdown(
        f"<div class='total-orcamento'>Valor total com margem"
        f"<strong>{formatar_moeda(total_dos_itens(itens, margem))}</strong></div>",
        unsafe_allow_html=True,
    )

    if st.button("Salvar", type="primary", key=f"{prefixo}_salvar"):
        if not itens:
            st.error("Adicione pelo menos um item de custo.")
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
            )
            dados_itens = construir_itens_model(novo_id, codigos, itens)

            servico.inserir("orcamentos", modelo_orc.to_dict())
            servico.inserir_varios("itens_custo", dados_itens)

            st.session_state["aviso"] = f"Orçamento {novo_id} criado."
            limpar_chaves(prefixo)
            st.rerun()
        except ValueError as erro:
            st.error(str(erro))


def preparar_edicao(prefixo: str, orcamento: dict, itens_planilha: list) -> None:
    """Carrega os dados do orçamento no session_state, só na primeira abertura."""
    if st.session_state.get(f"{prefixo}_pronto"):
        return
    status_atual = texto_puro(orcamento.get("status")).capitalize()
    st.session_state[f"{prefixo}_cliente"] = str(orcamento.get("cliente_id"))
    st.session_state[f"{prefixo}_status"] = (
        status_atual if status_atual in STATUS_OPCOES else STATUS_OPCOES[0]
    )
    st.session_state[f"{prefixo}_margem"] = para_numero(
        orcamento.get("margem_percentual")
    )
    st.session_state[f"{prefixo}_descricao"] = texto_puro(orcamento.get("descricao"))
    st.session_state[f"{prefixo}_itens"] = [
        {
            "descricao": texto_puro(i.get("descricao")),
            "categoria": texto_puro(i.get("categoria")) or CATEGORIAS[0],
            "quantidade": para_numero(i.get("quantidade")),
            "unidade": texto_puro(i.get("unidade")) or UNIDADES[0],
            "valor_unitario": para_numero(i.get("valor_unitario")),
        }
        for i in itens_do_orcamento(orcamento, itens_planilha)
    ]
    zerar_campos_item(prefixo)
    st.session_state[f"{prefixo}_pronto"] = True


@st.dialog("Editar orçamento", width="large")
def editar_orcamento(orcamento: dict, clientes: list, itens_planilha: list) -> None:
    """Abre a janela de edição, já preenchida, com os itens de custo."""
    servico = obter_servico()
    id_orcamento = str(orcamento.get("id"))
    prefixo = f"edit_orc_{id_orcamento}"
    preparar_edicao(prefixo, orcamento, itens_planilha)

    opcoes = opcoes_de_clientes(clientes)
    cliente_atual = str(orcamento.get("cliente_id"))
    if cliente_atual not in opcoes:
        opcoes[cliente_atual] = cliente_atual

    with st.container(border=True):
        fixos = st.columns(3)
        fixos[0].text_input("Código", value=id_orcamento, disabled=True)
        fixos[1].text_input(
            "Data de criação",
            value=formatar_data(orcamento.get("data_criacao")),
            disabled=True,
        )
        linha1 = st.columns(3)
        linha1[0].selectbox(
            "Cliente",
            options=list(opcoes.keys()),
            format_func=lambda i: opcoes[i],
            key=f"{prefixo}_cliente",
        )
        linha1[1].selectbox("Status", STATUS_OPCOES, key=f"{prefixo}_status")
        margem = linha1[2].number_input(
            "Margem (%)", min_value=0.0, step=1.0, key=f"{prefixo}_margem"
        )
        descricao = st.text_input("Descrição do orçamento", key=f"{prefixo}_descricao")

    itens = desenhar_itens(prefixo)

    st.markdown(
        f"<div class='total-orcamento'>Valor total com margem"
        f"<strong>{formatar_moeda(total_dos_itens(itens, margem))}</strong></div>",
        unsafe_allow_html=True,
    )

    if st.button("Salvar alterações", type="primary", key=f"{prefixo}_salvar"):
        if not itens:
            st.error("Deixe pelo menos um item de custo.")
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
    """Pede para digitar confirmo e, se bater, marca o orçamento como inativo."""
    id_orcamento = str(orcamento.get("id"))
    nome = orcamento.get("descricao") or id_orcamento
    st.markdown(
        f"Você vai excluir **{nome}**. Ele some da lista, mas fica na planilha."
    )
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


def desenhar_cabecalho(clientes: list) -> None:
    """Mostra o título da página e o botão de novo orçamento."""
    esquerda, direita = st.columns([4, 1])
    with esquerda:
        st.markdown(
            "<div class='cabecalho-pagina'><div class='sobretitulo'>"
            "Gestão social</div><h1>Orçamentos</h1>"
            "<p>Calcule custos, prepare propostas e acompanhe cada etapa.</p>"
            "</div>",
            unsafe_allow_html=True,
        )
    with direita:
        if st.button("➕ Novo orçamento", use_container_width=True):
            limpar_chaves("orc")
            novo_orcamento(clientes)


def desenhar_linha(
    orcamento: dict, indice: int, nomes: dict, itens: list, clientes: list
) -> None:
    """Desenha uma linha: orçamento, cliente, data, valor, status e ações."""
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
            data=lambda orc=orcamento, its=itens, nome=nome_cliente: gerar_pdf(
                orc, its, nome
            ),
            file_name=f"orcamento_{orcamento.get('id', indice)}.pdf",
            mime="application/pdf",
            key=f"baixar_{indice}",
            help="Baixar orçamento em PDF",
            on_click="ignore",
        )
        if editar.button("✏️", key=f"editar_{indice}", help="Editar registro"):
            limpar_chaves(f"edit_orc_{orcamento.get('id')}")
            editar_orcamento(orcamento, clientes, itens)
        if excluir.button("🗑", key=f"excluir_{indice}", help="Excluir registro"):
            confirmar_exclusao(orcamento)


def desenhar_lista(orcamentos: list, nomes: dict, itens: list, clientes: list) -> None:
    """Mostra o cartão com a busca e a lista de orçamentos ativos."""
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
            desenhar_linha(orcamento, indice, nomes, itens, clientes)


def main() -> None:
    """Monta a página de orçamentos inteira."""
    servico = obter_servico()
    exigir_login(servico)

    st.markdown(CSS_ORCAMENTOS, unsafe_allow_html=True)

    if "aviso" in st.session_state:
        st.success(st.session_state.pop("aviso"))
    orcamentos = servico.listar("orcamentos")
    itens = servico.listar("itens_custo")
    clientes = servico.listar("clientes")
    nomes = {str(c.get("id")): str(c.get("nome_empresa") or "") for c in clientes}
    desenhar_cabecalho(clientes)
    desenhar_lista(orcamentos, nomes, itens, clientes)
    st.caption("SofiM · Gestão para quem transforma.")


main()
