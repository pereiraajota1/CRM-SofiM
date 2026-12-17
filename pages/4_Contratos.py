"""Página de contratos do CRM SofiM: fechamento, PDF do contrato, NF e Google Drive."""
import html
import re
from datetime import date

import gspread
import streamlit as st
from fpdf import FPDF

from crm_sofim.services.auth_service import exigir_login
from crm_sofim.services.drive_service import enviar_pacote_contrato
from crm_sofim.services.sheets_service import SheetsService, limpar_cache
from crm_sofim.ui.tema import aplicar_tema

# ==============================================================================
# Configuração inicial, constantes e CSS
# ==============================================================================

aplicar_tema()

CABECALHO_CONTRATOS = [
    "id",
    "orcamento_id",
    "cliente_id",
    "data_contrato",
    "data_inicio",
    "prazo_entrega",
    "forma_pagamento",
    "valor_total",
    "pasta_drive_url",
    "nome_nota_fiscal",
    "ativo",
]

COLUNAS_PENDENTES = [1.8, 1.3, 0.9, 1.0, 1.1]
ROTULOS_PENDENTES = ["Orçamento aprovado", "Cliente", "Data", "Valor final", ""]

COLUNAS_GERADOS = [1.6, 1.2, 0.85, 0.95, 1.1, 0.8]
ROTULOS_GERADOS = ["Contrato", "Cliente", "Data", "Valor", "Nota Fiscal", "Drive"]

CSS_CONTRATOS = """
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
.celula-nf {
    padding: 10px 0;
    font-size: 13px;
    color: #1d1d1f;
    overflow-wrap: anywhere;
    line-height: 1.3;
}
.celula-forte { padding: 10px 0; font-size: 15px; color: #1d1d1f; font-weight: 600; }
.celula-nome {
    padding: 6px 0 6px 16px;
    font-size: 15px;
    color: #1d1d1f;
    font-weight: 600;
    line-height: 1.2;
}
.celula-sub { font-size: 12px; color: #6e6e73; font-weight: 400; }
.vazio { color: #6e6e73; padding: 20px 16px; font-size: 14px; }

.badge-pendente {
    display: inline-block;
    background: #e3f4e6;
    color: #1f7a3a;
    font-size: 12px;
    font-weight: 600;
    padding: 3px 10px;
    border-radius: 9999px;
    margin-left: 8px;
}

.resumo-contrato {
    background: #f5f5f7;
    border-radius: 12px;
    padding: 14px 18px;
    margin-bottom: 14px;
    font-size: 14px;
    color: #1d1d1f;
}
.resumo-contrato span { color: #6e6e73; }

[class*="st-key-atualizar_lista_contratos"] button {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 4px 6px !important;
    min-height: 0 !important;
    color: #6e6e73 !important;
    border-radius: 8px !important;
}
[class*="st-key-atualizar_lista_contratos"] button:hover {
    background: rgba(0, 0, 0, 0.06) !important;
    color: #1d1d1f !important;
}
</style>
"""


# ==============================================================================
# Dados e utilitários
# ==============================================================================

@st.cache_resource
def obter_servico() -> SheetsService:
    """Abre a conexão com a planilha uma vez só e reaproveita."""
    return SheetsService()


def garantir_aba_contratos(servico: SheetsService) -> None:
    """Garante que a aba 'contratos' exista e tenha todas as colunas esperadas."""
    try:
        ws = servico.planilha.worksheet("contratos")
    except gspread.WorksheetNotFound:
        ws = servico.planilha.add_worksheet(
            title="contratos", rows=200, cols=len(CABECALHO_CONTRATOS)
        )
        ws.append_row(CABECALHO_CONTRATOS, value_input_option="RAW")
        limpar_cache()
        return

    cabecalho_bruto = ws.row_values(1)
    cabecalho_atual = [str(c).strip() for c in cabecalho_bruto]

    if not any(cabecalho_atual):
        if len(CABECALHO_CONTRATOS) > ws.col_count:
            ws.add_cols(len(CABECALHO_CONTRATOS) - ws.col_count)
        ws.update(values=[CABECALHO_CONTRATOS], range_name="A1", raw=True)
        limpar_cache()
        return

    faltantes = [c for c in CABECALHO_CONTRATOS if c not in cabecalho_atual]
    if faltantes or cabecalho_atual != cabecalho_bruto:
        novo_cabecalho = cabecalho_atual + faltantes
        if len(novo_cabecalho) > ws.col_count:
            ws.add_cols(len(novo_cabecalho) - ws.col_count)
        ws.update(values=[novo_cabecalho], range_name="A1", raw=True)
        limpar_cache()


def proximo_codigo_contrato(servico: SheetsService) -> str:
    """Gera o próximo código de contrato, por exemplo CTR-001."""
    numeros = []
    for registro in servico.listar("contratos"):
        partes = str(registro.get("id", "")).split("-")
        if len(partes) == 2 and partes[1].isdigit():
            numeros.append(int(partes[1]))
    return f"CTR-{max(numeros, default=0) + 1:03d}"


def texto_seguro(valor: object) -> str:
    """Escapa texto para HTML seguro e exibe travessão quando vazio."""
    texto = str(valor).strip() if valor is not None else ""
    return html.escape(texto) if texto else "—"


def texto_puro(valor: object) -> str:
    """Converte qualquer valor em string limpa."""
    return "" if valor is None else str(valor).strip()


def nome_arquivo_limpo(texto: str) -> str:
    """Remove caracteres inválidos para nome de pasta ou arquivo no Drive."""
    limpo = re.sub(r'[\\/*?:"<>|]+', "", texto).strip()
    return limpo or "Documento"


def para_numero(valor: object) -> float:
    """Converte texto monetário ou numérico (vírgula ou ponto) em float."""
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
    """Formata float no padrão monetário brasileiro."""
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def formatar_data(valor: object) -> str:
    """Converte data ISO (AAAA-MM-DD) para DD/MM/AAAA."""
    texto = str(valor).strip() if valor is not None else ""
    if not texto:
        return "—"
    try:
        return date.fromisoformat(texto[:10]).strftime("%d/%m/%Y")
    except ValueError:
        return html.escape(texto)


def esta_ativo(registro: dict) -> bool:
    """Retorna False apenas se o registro estiver desativado logicamente."""
    return str(registro.get("ativo", True)).strip().lower() not in (
        "false",
        "0",
        "não",
        "nao",
    )


def itens_do_orcamento(orcamento: dict, itens: list) -> list:
    """Filtra os itens pertencentes ao orçamento informado."""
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


def formatar_documento(valor: object) -> str:
    """Formata CPF ou CNPJ com pontuação."""
    digitos = "".join(c for c in str(valor or "") if c.isdigit())
    if not digitos:
        return "Não informado"
    if len(digitos) <= 11:
        d = digitos.zfill(11)
        return f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}"
    d = digitos.zfill(14)
    return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"


# ==============================================================================
# Geração dos PDFs (Orçamento + Contrato)
# ==============================================================================

def texto_pdf(valor: object) -> str:
    """Normaliza caracteres fora do Latin-1 para exibição segura no FPDF."""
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


def gerar_pdf_orcamento(orcamento: dict, itens: list, nome_cliente: str) -> bytes:
    """Gera o PDF da proposta comercial (mesmo padrão da página Orçamentos)."""
    itens_orc = itens_do_orcamento(orcamento, itens)
    servicos_orc = [
        i
        for i in itens_orc
        if str(i.get("tipo_item", "servico")).strip().lower() != "custo_variavel"
    ]
    custo_servicos, _, total_final = calcular_totais_orcamento(orcamento, itens)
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

    limite_rev = int(para_numero(orcamento.get("limite_revisoes") or 3))
    valor_extra = para_numero(orcamento.get("valor_revisao_extra"))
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
    texto_rev = (
        f"Este orçamento contempla até {limite_rev} rodada(s) de alterações/revisões sem custo adicional. "
        f"A partir da {limite_rev + 1}ª solicitação de alteração, será cobrado o valor adicional de "
        f"{formatar_moeda(valor_extra)} por revisão extra."
    )
    pdf.multi_cell(0, 6, texto_pdf(texto_rev))
    return bytes(pdf.output())


def gerar_pdf_contrato(
    codigo_contrato: str,
    orcamento: dict,
    cliente: dict,
    itens: list,
    dados_contrato: dict,
) -> bytes:
    """Gera o PDF formal do Contrato de Prestação de Serviços."""
    itens_orc = itens_do_orcamento(orcamento, itens)
    servicos_orc = [
        i
        for i in itens_orc
        if str(i.get("tipo_item", "servico")).strip().lower() != "custo_variavel"
    ]
    _, _, total_final = calcular_totais_orcamento(orcamento, itens)

    nome_empresa = texto_puro(cliente.get("nome_empresa")) or "Cliente"
    razao = texto_puro(cliente.get("razao_social")) or nome_empresa
    documento = formatar_documento(cliente.get("documento"))
    responsavel = texto_puro(cliente.get("responsavel")) or "Representante Legal"
    endereco_partes = [
        texto_puro(cliente.get("rua")),
        texto_puro(cliente.get("cidade")),
        f"CEP {texto_puro(cliente.get('cep'))}" if texto_puro(cliente.get("cep")) else "",
    ]
    endereco = ", ".join(p for p in endereco_partes if p) or "Endereço não informado"

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    # Cabeçalho SofiM
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(11, 37, 69)
    pdf.cell(0, 9, "SofiM", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(110, 110, 115)
    pdf.cell(0, 5, texto_pdf("Gestão para quem transforma."), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)

    # Título do Contrato
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(29, 29, 31)
    pdf.cell(
        0,
        8,
        texto_pdf(
            f"CONTRATO DE PRESTAÇÃO DE SERVIÇOS · {codigo_contrato} (Ref. {orcamento.get('id', '')})"
        ),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(3)

    def bloco_clausula(titulo: str, corpo: str) -> None:
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(11, 37, 69)
        pdf.cell(0, 7, texto_pdf(titulo), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(29, 29, 31)
        pdf.multi_cell(0, 5.5, texto_pdf(corpo))
        pdf.ln(3)

    # 1. Partes
    texto_partes = (
        f"CONTRATANTE: {razao} ({nome_empresa}), inscrita sob CPF/CNPJ {documento}, "
        f"com endereço em {endereco}, neste ato representada por {responsavel}.\n"
        f"CONTRATADA: SofiM, doravante denominada simplesmente CONTRATADA."
    )
    bloco_clausula("1. DAS PARTES", texto_partes)

    # 2. Objeto e Serviços
    if servicos_orc:
        lista_servicos = "\n".join(
            f"- {texto_puro(s.get('descricao'))} ({para_numero(s.get('quantidade')):g} {texto_puro(s.get('unidade'))})"
            for s in servicos_orc
        )
    else:
        lista_servicos = "- Conforme escopo descrito acima."

    texto_objeto = (
        f"{dados_contrato['escopo']}\n\n"
        f"Serviços contemplados neste contrato:\n{lista_servicos}\n"
        f"Local de execução: {orcamento.get('local_servico') or 'A definir entre as partes'}."
    )
    bloco_clausula("2. DO OBJETO E ESCOPO", texto_objeto)

    # 3. Prazo
    texto_prazo = (
        f"Início previsto para {formatar_data(dados_contrato['data_inicio'])}, "
        f"com prazo de entrega/execução estimado em: {dados_contrato['prazo_entrega']}."
    )
    bloco_clausula("3. DO PRAZO DE EXECUÇÃO", texto_prazo)

    # 4. Valor e Pagamento
    texto_pagamento = (
        f"Pela prestação dos serviços descritos, a CONTRATANTE pagará à CONTRATADA o valor total de "
        f"{formatar_moeda(total_final)}, nas seguintes condições: {dados_contrato['forma_pagamento']}."
    )
    bloco_clausula("4. DO INVESTIMENTO E CONDIÇÕES DE PAGAMENTO", texto_pagamento)

    # 5. Revisões
    limite_rev = int(para_numero(orcamento.get("limite_revisoes") or 3))
    valor_extra = para_numero(orcamento.get("valor_revisao_extra"))
    texto_rev = (
        f"Estão inclusas até {limite_rev} rodada(s) de alterações/revisões sem custo adicional. "
        f"Solicitações excedentes serão cobradas à parte no valor de {formatar_moeda(valor_extra)} por revisão extra."
    )
    bloco_clausula("5. DAS ALTERAÇÕES E REVISÕES", texto_rev)

    # 6. Cláusulas adicionais (se houver)
    if dados_contrato.get("clausulas_extras", "").strip():
        bloco_clausula(
            "6. DISPOSIÇÕES ESPECÍFICAS", dados_contrato["clausulas_extras"].strip()
        )

    pdf.ln(4)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(
        0,
        6,
        texto_pdf(f"Ilhéus/BA, {formatar_data(dados_contrato['data_contrato'])}."),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(14)

    # Assinaturas
    pdf.cell(90, 6, "_" * 38, align="C")
    pdf.cell(10, 6, "")
    pdf.cell(90, 6, "_" * 38, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "B", 9)
    pdf.cell(90, 5, texto_pdf("SofiM (CONTRATADA)"), align="C")
    pdf.cell(10, 5, "")
    pdf.cell(90, 5, texto_pdf(f"{nome_empresa} (CONTRATANTE)"), align="C")

    return bytes(pdf.output())


# ==============================================================================
# Modal de criação do contrato + upload da Nota Fiscal + envio ao Drive
# ==============================================================================

@st.dialog("Criar contrato e salvar no Google Drive", width="large")
def abrir_modal_contrato(orcamento: dict, cliente: dict, itens: list) -> None:
    """Exibe formulário editável do contrato, upload de NF e salva tudo no Drive."""
    servico = obter_servico()
    id_orc = texto_puro(orcamento.get("id"))
    nome_cliente = (
        texto_puro(cliente.get("nome_empresa")) or str(orcamento.get("cliente_id"))
    )
    _, _, valor_total = calcular_totais_orcamento(orcamento, itens)

    st.markdown(
        f"<div class='resumo-contrato'>"
        f"<strong>{texto_seguro(orcamento.get('descricao'))}</strong> ({texto_seguro(id_orc)})<br>"
        f"<span>Cliente:</span> {texto_seguro(nome_cliente)} &nbsp;·&nbsp; "
        f"<span>Valor total:</span> <strong>{formatar_moeda(valor_total)}</strong>"
        f"</div>",
        unsafe_allow_html=True,
    )

    with st.form(f"form_contrato_{id_orc}"):
        col1, col2 = st.columns(2)
        data_contrato = col1.date_input("Data do contrato", value=date.today())
        data_inicio = col2.date_input("Início previsto da execução", value=date.today())

        col3, col4 = st.columns(2)
        prazo_entrega = col3.text_input(
            "Prazo de entrega / execução",
            value="15 dias úteis após o início",
        )
        forma_pagamento = col4.text_input(
            "Forma de pagamento",
            value="50% na assinatura do contrato e 50% na entrega",
        )

        escopo = st.text_area(
            "Objeto / Escopo do contrato (editável)",
            value=f"Prestação de serviços referente ao projeto: {texto_puro(orcamento.get('descricao'))}.",
            height=90,
        )

        clausulas_extras = st.text_area(
            "Cláusulas ou observações adicionais (opcional)",
            placeholder="Ex.: Direitos de uso de imagem, cronograma de gravação, entregas em formato vertical...",
            height=80,
        )

        nota_fiscal = st.file_uploader(
            "Upload da Nota Fiscal (PDF, PNG ou JPG)",
            type=["pdf", "png", "jpg", "jpeg"],
        )

        enviado = st.form_submit_button(
            "Gerar contrato e salvar no Google Drive",
            type="primary",
            use_container_width=True,
        )

    if enviado:
        if not prazo_entrega.strip() or not forma_pagamento.strip() or not escopo.strip():
            st.error("Preencha prazo de entrega, forma de pagamento e escopo.")
            return
        if nota_fiscal is None:
            st.error("Anexe o arquivo da Nota Fiscal antes de salvar.")
            return

        with st.spinner("Gerando PDFs e salvando pacote no Google Drive..."):
            try:
                garantir_aba_contratos(servico)
                novo_ctr_id = proximo_codigo_contrato(servico)
                dados_contrato = {
                    "data_contrato": data_contrato.isoformat(),
                    "data_inicio": data_inicio.isoformat(),
                    "prazo_entrega": prazo_entrega.strip(),
                    "forma_pagamento": forma_pagamento.strip(),
                    "escopo": escopo.strip(),
                    "clausulas_extras": clausulas_extras,
                }

                pdf_orcamento_bytes = gerar_pdf_orcamento(orcamento, itens, nome_cliente)
                pdf_contrato_bytes = gerar_pdf_contrato(
                    novo_ctr_id, orcamento, cliente, itens, dados_contrato
                )
                nf_bytes = nota_fiscal.getvalue()
                nf_mime = nota_fiscal.type or "application/octet-stream"

                nome_pasta = nome_arquivo_limpo(f"{id_orc} - {nome_cliente}")
                arquivos_drive = [
                    {
                        "nome": nome_arquivo_limpo(f"{id_orc}_Orcamento.pdf"),
                        "mime_type": "application/pdf",
                        "conteudo": pdf_orcamento_bytes,
                    },
                    {
                        "nome": nome_arquivo_limpo(f"{novo_ctr_id}_Contrato.pdf"),
                        "mime_type": "application/pdf",
                        "conteudo": pdf_contrato_bytes,
                    },
                    {
                        "nome": nome_arquivo_limpo(f"NF_{nota_fiscal.name}"),
                        "mime_type": nf_mime,
                        "conteudo": nf_bytes,
                    },
                ]

                retorno_drive = enviar_pacote_contrato(nome_pasta, arquivos_drive)
                pasta_url = str(retorno_drive.get("pasta_url") or "").strip()

                servico.inserir(
                    "contratos",
                    {
                        "id": novo_ctr_id,
                        "orcamento_id": id_orc,
                        "cliente_id": str(orcamento.get("cliente_id", "")),
                        "data_contrato": data_contrato.isoformat(),
                        "data_inicio": data_inicio.isoformat(),
                        "prazo_entrega": prazo_entrega.strip(),
                        "forma_pagamento": forma_pagamento.strip(),
                        "valor_total": round(valor_total, 2),
                        "pasta_drive_url": pasta_url,
                        "nome_nota_fiscal": nota_fiscal.name,
                        "ativo": True,
                    },
                )

                # Atualiza status do orçamento para sair da fila de pendentes
                servico.atualizar(
                    "orcamentos",
                    id_orc,
                    {"status": "Contrato gerado"},
                )

                st.session_state["aviso"] = (
                    f"Contrato {novo_ctr_id} gerado! Pasta '{nome_pasta}' criada no "
                    "Google Drive com Orçamento, Contrato e Nota Fiscal."
                )
                st.rerun()
            except Exception as erro:
                st.error(str(erro))


# ==============================================================================
# Componentes da interface
# ==============================================================================

def desenhar_cabecalho() -> None:
    """Renderiza título e subtítulo da página."""
    st.markdown(
        "<div class='cabecalho-pagina'><div class='sobretitulo'>"
        "Fechamento</div><h1>Contratos</h1>"
        "<p>Gere contratos a partir de orçamentos aprovados, anexe a Nota Fiscal e arquive no Google Drive.</p>"
        "</div>",
        unsafe_allow_html=True,
    )


def desenhar_tabela_cabecalho(colunas: list[float], rotulos: list[str]) -> None:
    """Renderiza o cabeçalho das tabelas com as mesmas proporções das linhas."""
    colunas_html = "".join(
        f"<div style='flex:{peso};'>{rotulo}</div>"
        for peso, rotulo in zip(colunas, rotulos)
    )
    st.markdown(
        f"<div class='cabecalho-tabela'>{colunas_html}</div>",
        unsafe_allow_html=True,
    )


def desenhar_pendentes(
    aprovados: list, mapa_clientes: dict, itens: list
) -> None:
    """Bloco 1: Orçamentos aprovados prontos para virar contrato."""
    with st.container(border=True):
        titulo, btn_atualizar = st.columns([4.7, 0.3], vertical_alignment="center")
        qtd = len(aprovados)
        badge = f"<span class='badge-pendente'>{qtd} pronto(s)</span>" if qtd else ""
        titulo.markdown(
            f"**Orçamentos aprovados aguardando contrato** {badge}",
            unsafe_allow_html=True,
        )
        if btn_atualizar.button(
            "",
            icon=":material/refresh:",
            key="atualizar_lista_contratos_pend",
            help="Atualizar fila",
        ):
            limpar_cache()
            st.rerun()

        desenhar_tabela_cabecalho(COLUNAS_PENDENTES, ROTULOS_PENDENTES)

        if not aprovados:
            st.markdown(
                "<div class='vazio'>Nenhum orçamento aprovado pendente. "
                "Quando um orçamento for marcado como 'Aprovado', ele aparecerá aqui automaticamente.</div>",
                unsafe_allow_html=True,
            )
            return

        for idx, orc in enumerate(aprovados):
            id_orc = texto_puro(orc.get("id"))
            cliente = mapa_clientes.get(str(orc.get("cliente_id")), {})
            nome_cliente = (
                texto_puro(cliente.get("nome_empresa")) or str(orc.get("cliente_id"))
            )
            _, _, valor_total = calcular_totais_orcamento(orc, itens)

            c_orc, c_cli, c_data, c_val, c_acao = st.columns(
                COLUNAS_PENDENTES, vertical_alignment="center"
            )
            c_orc.markdown(
                f"<div class='celula-nome'>{texto_seguro(orc.get('descricao'))}"
                f"<div class='celula-sub'>{texto_seguro(id_orc)}</div></div>",
                unsafe_allow_html=True,
            )
            c_cli.markdown(
                f"<div class='celula'>{texto_seguro(nome_cliente)}</div>",
                unsafe_allow_html=True,
            )
            c_data.markdown(
                f"<div class='celula'>{formatar_data(orc.get('data_criacao'))}</div>",
                unsafe_allow_html=True,
            )
            c_val.markdown(
                f"<div class='celula-forte'>{formatar_moeda(valor_total)}</div>",
                unsafe_allow_html=True,
            )
            if c_acao.button(
                "Criar contrato",
                key=f"criar_ctr_{id_orc}_{idx}",
                type="primary",
                use_container_width=True,
            ):
                abrir_modal_contrato(orc, cliente, itens)


def desenhar_gerados(contratos: list, mapa_clientes: dict) -> None:
    """Bloco 2: Histórico de contratos gerados com acesso direto à pasta do Drive."""
    with st.container(border=True):
        titulo, btn_atualizar, campo_busca = st.columns(
            [2.7, 0.3, 2], vertical_alignment="center"
        )
        titulo.markdown("**Contratos gerados**")
        if btn_atualizar.button(
            "",
            icon=":material/refresh:",
            key="atualizar_lista_contratos_gerados",
            help="Atualizar contratos gerados",
        ):
            limpar_cache()
            st.rerun()
        busca = campo_busca.text_input(
            "Buscar",
            placeholder="Buscar por contrato, orçamento ou cliente",
            label_visibility="collapsed",
            key="busca_contratos",
        )

        desenhar_tabela_cabecalho(COLUNAS_GERADOS, ROTULOS_GERADOS)

        ativos = [c for c in contratos if esta_ativo(c)]
        termo = busca.strip().lower()
        if termo:
            ativos = [
                c
                for c in ativos
                if termo in str(c.get("id", "")).lower()
                or termo in str(c.get("orcamento_id", "")).lower()
                or termo
                in str(
                    mapa_clientes.get(str(c.get("cliente_id")), {}).get(
                        "nome_empresa", ""
                    )
                ).lower()
            ]

        if not ativos:
            st.markdown(
                "<div class='vazio'>Nenhum contrato gerado ainda.</div>",
                unsafe_allow_html=True,
            )
            return

        for ctr in reversed(ativos):
            cliente = mapa_clientes.get(str(ctr.get("cliente_id")), {})
            nome_cliente = (
                texto_puro(cliente.get("nome_empresa")) or str(ctr.get("cliente_id"))
            )
            url_drive = texto_puro(ctr.get("pasta_drive_url"))

            c_ctr, c_cli, c_data, c_val, c_nf, c_drive = st.columns(
                COLUNAS_GERADOS, vertical_alignment="center"
            )
            c_ctr.markdown(
                f"<div class='celula-nome'>{texto_seguro(ctr.get('id'))}"
                f"<div class='celula-sub'>Ref. {texto_seguro(ctr.get('orcamento_id'))}</div></div>",
                unsafe_allow_html=True,
            )
            c_cli.markdown(
                f"<div class='celula'>{texto_seguro(nome_cliente)}</div>",
                unsafe_allow_html=True,
            )
            c_data.markdown(
                f"<div class='celula'>{formatar_data(ctr.get('data_contrato'))}</div>",
                unsafe_allow_html=True,
            )
            c_val.markdown(
                f"<div class='celula-forte'>{formatar_moeda(para_numero(ctr.get('valor_total')))}</div>",
                unsafe_allow_html=True,
            )
            c_nf.markdown(
                f"<div class='celula-nf'>{texto_seguro(ctr.get('nome_nota_fiscal'))}</div>",
                unsafe_allow_html=True,
            )
            if url_drive.startswith(("http://", "https://")):
                c_drive.link_button("Abrir Drive", url_drive, use_container_width=True)
            else:
                c_drive.markdown("<div class='celula'>—</div>", unsafe_allow_html=True)


# ==============================================================================
# Ponto de entrada
# ==============================================================================

def main() -> None:
    """Monta a página de contratos."""
    servico = obter_servico()
    exigir_login(servico)
    garantir_aba_contratos(servico)

    st.markdown(CSS_CONTRATOS, unsafe_allow_html=True)

    if "aviso" in st.session_state:
        st.success(st.session_state.pop("aviso"))

    orcamentos = servico.listar("orcamentos")
    itens = servico.listar("itens_custo")
    clientes = servico.listar("clientes")
    contratos = servico.listar("contratos")

    mapa_clientes = {str(c.get("id")): c for c in clientes}
    aprovados = [
        o
        for o in orcamentos
        if esta_ativo(o) and texto_puro(o.get("status")).lower() == "aprovado"
    ]

    desenhar_cabecalho()
    desenhar_pendentes(aprovados, mapa_clientes, itens)
    st.write("")
    desenhar_gerados(contratos, mapa_clientes)
    st.caption("SofiM · Gestão para quem transforma.")


main()
