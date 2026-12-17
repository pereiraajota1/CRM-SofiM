"""Geração unificada do PDF de proposta comercial e totais de orçamento."""
from datetime import date

from fpdf import FPDF

from crm_sofim.models.item_custo import ItemCusto
from crm_sofim.models.orcamento import Orcamento

_SUBSTITUICOES_LATIN1 = {
    "—": "-",
    "–": "-",
    "•": "-",
    "“": '"',
    "”": '"',
    "’": "'",
    "‘": "'",
    "\u00a0": " ",
}


def _formatar_moeda(valor: float) -> str:
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def _formatar_data(valor: object) -> str:
    if isinstance(valor, date):
        return valor.strftime("%d/%m/%Y")
    texto = str(valor).strip() if valor is not None else ""
    if not texto:
        return "—"
    try:
        return date.fromisoformat(texto[:10]).strftime("%d/%m/%Y")
    except ValueError:
        return texto


def itens_do_orcamento(
    orcamento: Orcamento, itens: list[ItemCusto]
) -> list[ItemCusto]:
    """Filtra os itens pertencentes ao orçamento informado."""
    return [item for item in itens if item.orcamento_id == orcamento.id]


def calcular_totais_orcamento(
    orcamento: Orcamento, itens: list[ItemCusto]
) -> tuple[float, float, float]:
    """Devolve (custo_fixo_servicos, custo_variavel, valor_final_com_margem)."""
    itens_orc = itens_do_orcamento(orcamento, itens)
    custo_servicos = sum(
        i.quantidade * i.valor_unitario for i in itens_orc if not i.eh_custo_variavel
    )
    custo_variaveis = sum(
        i.quantidade * i.valor_unitario for i in itens_orc if i.eh_custo_variavel
    )
    custo_total = custo_servicos + custo_variaveis
    total_final = custo_total * (1 + orcamento.margem_percentual / 100)
    return custo_servicos, custo_variaveis, total_final


def texto_pdf(valor: object) -> str:
    """Normaliza caracteres fora do Latin-1 para exibição segura no FPDF."""
    texto = str(valor).strip() if valor is not None else ""
    for antigo, novo in _SUBSTITUICOES_LATIN1.items():
        texto = texto.replace(antigo, novo)
    return texto.encode("latin-1", "replace").decode("latin-1")


def gerar_pdf_orcamento(
    orcamento: Orcamento, itens: list[ItemCusto], nome_cliente: str
) -> bytes:
    """Gera o PDF da proposta: dilui custos variáveis nos serviços e exibe política de revisões."""
    itens_orc = itens_do_orcamento(orcamento, itens)
    servicos_orc = [i for i in itens_orc if not i.eh_custo_variavel]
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
        texto_pdf(f"Proposta Comercial · {orcamento.id}"),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(2)

    dados = [
        ("Projeto", orcamento.descricao),
        ("Cliente", nome_cliente),
        ("Local", orcamento.local_servico or "A definir"),
        ("Data", _formatar_data(orcamento.data_criacao)),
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
        pdf.cell(larguras[3], 8, _formatar_moeda(valor_cliente_item), align="R")
        pdf.ln()

    if not servicos_orc:
        pdf.cell(0, 8, texto_pdf("Nenhum serviço listado nesta proposta."))
        pdf.ln()

    pdf.ln(4)
    largura_rotulo = sum(larguras[:3])
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(11, 37, 69)
    pdf.cell(largura_rotulo, 10, "Investimento Total", align="R")
    pdf.cell(larguras[3], 10, _formatar_moeda(total_final), align="R")
    pdf.ln(12)

    limite_rev = orcamento.limite_revisoes
    valor_extra = orcamento.valor_revisao_extra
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
        f"{_formatar_moeda(valor_extra)} por revisão extra."
    )
    pdf.multi_cell(0, 6, texto_pdf(texto_rev))
    return bytes(pdf.output())
