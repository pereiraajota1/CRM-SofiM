"""Página de contratos do CRM SofiM: upload de contrato/NF, PDF do orçamento e Google Drive."""
import re
from datetime import date

import streamlit as st

from crm_sofim.models.cliente import Cliente
from crm_sofim.models.contrato import Contrato
from crm_sofim.models.item_custo import ItemCusto
from crm_sofim.models.orcamento import Orcamento
from crm_sofim.services.auth_service import exigir_login
from crm_sofim.services.drive_service import enviar_pacote_contrato
from crm_sofim.services.pdf_service import (
    calcular_totais_orcamento,
    gerar_pdf_orcamento,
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

CABECALHO_CONTRATOS = [
    "id",
    "orcamento_id",
    "cliente_id",
    "data_contrato",
    "valor_total",
    "nome_contrato",
    "nome_nota_fiscal",
    "pasta_drive_url",
    "ativo",
]

COLUNAS_PENDENTES = [2.0, 1.4, 0.9, 1.0, 0.45]
ROTULOS_PENDENTES = ["Orçamento aprovado", "Cliente", "Data", "Valor final", ""]

COLUNAS_GERADOS = [1.35, 1.1, 0.8, 0.85, 1.1, 1.1, 0.8]
ROTULOS_GERADOS = [
    "Registro",
    "Cliente",
    "Data",
    "Valor",
    "Contrato",
    "Nota Fiscal",
    "Drive",
]

CSS_CONTRATOS = """
<style>
.celula-arquivo {
    padding: 10px 0;
    font-size: 13px;
    color: #1d1d1f;
    overflow-wrap: anywhere;
    line-height: 1.3;
}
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

/* Botão de upload da linha (mesmo padrão dos ícones de Clientes e Orçamentos) */
[class*="st-key-subir_docs_"] {
    display: flex;
    justify-content: flex-end;
}
[class*="st-key-subir_docs_"] button {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 6px 8px !important;
    min-width: 36px !important;
    min-height: 36px !important;
    border-radius: 8px !important;
    color: #0066cc !important;
    overflow: visible !important;
}
[class*="st-key-subir_docs_"] button:hover {
    background: #e8f1fb !important;
    color: #004c99 !important;
}
</style>
"""


# ==============================================================================
# Dados e utilitários (somente via models e repositório)
# ==============================================================================

@st.cache_resource
def obter_servico() -> SheetsService:
    """Abre a conexão com o repositório de dados uma vez só e reaproveita."""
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


def carregar_contratos(servico: SheetsService) -> list[Contrato]:
    """Lê contratos preservando o valor numérico exato (sem perda de vírgula)."""
    valores_exatos = servico.obter_mapa_numerico("contratos", "id", "valor_total")
    contratos: list[Contrato] = []
    for registro in servico.listar("contratos"):
        dados = dict(registro)
        chave = str(dados.get("id") or "").strip()
        if chave in valores_exatos:
            dados["valor_total"] = valores_exatos[chave]
        contratos.append(Contrato.from_dict(dados))
    return contratos


def proximo_codigo_contrato(contratos: list[Contrato]) -> str:
    """Gera o próximo código de registro, por exemplo CTR-001."""
    numeros = []
    for ctr in contratos:
        partes = ctr.id.split("-")
        if len(partes) == 2 and partes[1].isdigit():
            numeros.append(int(partes[1]))
    return f"CTR-{max(numeros, default=0) + 1:03d}"


def nome_arquivo_limpo(texto: str) -> str:
    """Remove caracteres inválidos para nome de pasta ou arquivo no Drive."""
    limpo = re.sub(r'[\\/*?:"<>|]+', "", texto).strip()
    return limpo or "Documento"


def nome_do_cliente(
    mapa_clientes: dict[str, Cliente], cliente_id: str
) -> str:
    """Retorna o nome fantasia do cliente ou o próprio ID como fallback."""
    cliente = mapa_clientes.get(cliente_id)
    if cliente and cliente.nome_empresa:
        return cliente.nome_empresa
    return cliente_id


# ==============================================================================
# Modal de upload (Contrato + Nota Fiscal) + PDF do orçamento para o Drive
# ==============================================================================

@st.dialog("Subir contrato e Nota Fiscal", width="large")
def abrir_modal_documentos(
    orcamento: Orcamento, cliente: Cliente | None, itens: list[ItemCusto]
) -> None:
    """Recebe contrato e Nota Fiscal, gera o PDF do orçamento e salva os 3 no Drive."""
    servico = obter_servico()
    nome_cliente = (
        cliente.nome_empresa
        if cliente and cliente.nome_empresa
        else orcamento.cliente_id
    )
    _, _, valor_total = calcular_totais_orcamento(orcamento, itens)

    st.markdown(
        f"<div class='resumo-contrato'>"
        f"<strong>{texto_seguro(orcamento.descricao)}</strong> ({texto_seguro(orcamento.id)})<br>"
        f"<span>Cliente:</span> {texto_seguro(nome_cliente)} &nbsp;·&nbsp; "
        f"<span>Valor total:</span> <strong>{formatar_moeda(valor_total)}</strong>"
        f"</div>",
        unsafe_allow_html=True,
    )
    st.caption(
        "O PDF do orçamento será gerado automaticamente e salvo junto com o contrato "
        "e a Nota Fiscal na pasta do Google Drive."
    )

    with st.form(f"form_docs_{orcamento.id}"):
        data_contrato = st.date_input("Data do fechamento", value=date.today())

        arquivo_contrato = st.file_uploader(
            "Contrato (PDF, DOC, DOCX, PNG ou JPG)",
            type=["pdf", "doc", "docx", "png", "jpg", "jpeg"],
            key=f"upload_ctr_{orcamento.id}",
        )

        nota_fiscal = st.file_uploader(
            "Nota Fiscal (PDF, PNG ou JPG)",
            type=["pdf", "png", "jpg", "jpeg"],
            key=f"upload_nf_{orcamento.id}",
        )

        enviado = st.form_submit_button(
            "Salvar documentos no Google Drive",
            type="primary",
            use_container_width=True,
        )

    if enviado:
        if arquivo_contrato is None:
            st.error("Anexe o arquivo do Contrato antes de salvar.")
            return
        if nota_fiscal is None:
            st.error("Anexe o arquivo da Nota Fiscal antes de salvar.")
            return

        with st.spinner(
            "Gerando PDF do orçamento e enviando arquivos para o Google Drive..."
        ):
            try:
                servico.garantir_tabela("contratos", CABECALHO_CONTRATOS)
                contratos_atuais = carregar_contratos(servico)
                novo_ctr_id = proximo_codigo_contrato(contratos_atuais)

                pdf_orcamento_bytes = gerar_pdf_orcamento(
                    orcamento, itens, nome_cliente
                )

                nome_pasta = nome_arquivo_limpo(f"{orcamento.id} - {nome_cliente}")
                arquivos_drive = [
                    {
                        "nome": nome_arquivo_limpo(f"{orcamento.id}_Orcamento.pdf"),
                        "mime_type": "application/pdf",
                        "conteudo": pdf_orcamento_bytes,
                    },
                    {
                        "nome": nome_arquivo_limpo(f"Contrato_{arquivo_contrato.name}"),
                        "mime_type": arquivo_contrato.type or "application/octet-stream",
                        "conteudo": arquivo_contrato.getvalue(),
                    },
                    {
                        "nome": nome_arquivo_limpo(f"NF_{nota_fiscal.name}"),
                        "mime_type": nota_fiscal.type or "application/octet-stream",
                        "conteudo": nota_fiscal.getvalue(),
                    },
                ]

                retorno_drive = enviar_pacote_contrato(nome_pasta, arquivos_drive)
                pasta_url = str(retorno_drive.get("pasta_url") or "").strip()

                novo_contrato = Contrato(
                    id=novo_ctr_id,
                    orcamento_id=orcamento.id,
                    cliente_id=orcamento.cliente_id,
                    data_contrato=data_contrato,
                    valor_total=round(valor_total, 2),
                    nome_contrato=arquivo_contrato.name,
                    nome_nota_fiscal=nota_fiscal.name,
                    pasta_drive_url=pasta_url,
                    ativo=True,
                )
                servico.inserir("contratos", novo_contrato.to_dict())

                # Atualiza o orçamento completo via model (sem patch parcial)
                orcamento_atualizado = orcamento.com_status("Contrato gerado")
                servico.atualizar(
                    "orcamentos",
                    orcamento_atualizado.id,
                    orcamento_atualizado.to_dict(),
                )

                st.session_state["aviso"] = (
                    f"Documentos salvos ({novo_ctr_id})! Pasta '{nome_pasta}' criada no "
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
    desenhar_cabecalho_pagina(
        "Fechamento",
        "Contratos e NF",
        "Suba o contrato e a Nota Fiscal dos orçamentos aprovados — o app gera apenas o PDF do orçamento e arquiva tudo no Google Drive.",
    )


def desenhar_pendentes(
    aprovados: list[Orcamento],
    mapa_clientes: dict[str, Cliente],
    itens: list[ItemCusto],
) -> None:
    """Bloco 1: Orçamentos aprovados aguardando upload de contrato e NF."""
    with st.container(border=True):
        titulo, btn_atualizar = st.columns([4.7, 0.3], vertical_alignment="center")
        qtd = len(aprovados)
        badge = f"<span class='badge-pendente'>{qtd} pronto(s)</span>" if qtd else ""
        titulo.markdown(
            f"**Orçamentos aprovados aguardando documentos** {badge}",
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

        desenhar_cabecalho_tabela(COLUNAS_PENDENTES, ROTULOS_PENDENTES)

        if not aprovados:
            st.markdown(
                "<div class='vazio'>Nenhum orçamento aprovado pendente. "
                "Quando um orçamento for marcado como 'Aprovado', ele aparecerá aqui automaticamente.</div>",
                unsafe_allow_html=True,
            )
            return

        for idx, orc in enumerate(aprovados):
            cliente = mapa_clientes.get(orc.cliente_id)
            nome_cliente = nome_do_cliente(mapa_clientes, orc.cliente_id)
            _, _, valor_total = calcular_totais_orcamento(orc, itens)

            c_orc, c_cli, c_data, c_val, c_acao = st.columns(
                COLUNAS_PENDENTES, vertical_alignment="center"
            )
            c_orc.markdown(
                f"<div class='celula-nome'>{texto_seguro(orc.descricao)}"
                f"<div class='celula-sub'>{texto_seguro(orc.id)}</div></div>",
                unsafe_allow_html=True,
            )
            c_cli.markdown(
                f"<div class='celula'>{texto_seguro(nome_cliente)}</div>",
                unsafe_allow_html=True,
            )
            c_data.markdown(
                f"<div class='celula'>{formatar_data(orc.data_criacao)}</div>",
                unsafe_allow_html=True,
            )
            c_val.markdown(
                f"<div class='celula-forte'>{formatar_moeda(valor_total)}</div>",
                unsafe_allow_html=True,
            )
            if c_acao.button(
                "",
                icon=":material/cloud_upload:",
                key=f"subir_docs_{orc.id}_{idx}",
                help="Subir contrato e Nota Fiscal",
            ):
                abrir_modal_documentos(orc, cliente, itens)


def desenhar_gerados(
    contratos: list[Contrato], mapa_clientes: dict[str, Cliente]
) -> None:
    """Bloco 2: Histórico de pacotes arquivados com acesso direto à pasta do Drive."""
    with st.container(border=True):
        titulo, btn_atualizar, campo_busca = st.columns(
            [2.7, 0.3, 2], vertical_alignment="center"
        )
        titulo.markdown("**Documentos arquivados**")
        if btn_atualizar.button(
            "",
            icon=":material/refresh:",
            key="atualizar_lista_contratos_gerados",
            help="Atualizar documentos arquivados",
        ):
            limpar_cache()
            st.rerun()
        busca = campo_busca.text_input(
            "Buscar",
            placeholder="Buscar por código, orçamento, cliente ou arquivo",
            label_visibility="collapsed",
            key="busca_contratos",
        )

        desenhar_cabecalho_tabela(COLUNAS_GERADOS, ROTULOS_GERADOS)

        ativos = [ctr for ctr in contratos if ctr.ativo]
        termo = busca.strip().lower()
        if termo:
            ativos = [
                ctr
                for ctr in ativos
                if termo in ctr.id.lower()
                or termo in ctr.orcamento_id.lower()
                or termo in ctr.nome_contrato.lower()
                or termo in ctr.nome_nota_fiscal.lower()
                or termo in nome_do_cliente(mapa_clientes, ctr.cliente_id).lower()
            ]

        if not ativos:
            st.markdown(
                "<div class='vazio'>Nenhum documento arquivado ainda.</div>",
                unsafe_allow_html=True,
            )
            return

        for ctr in reversed(ativos):
            nome_cliente = nome_do_cliente(mapa_clientes, ctr.cliente_id)
            url_drive = ctr.pasta_drive_url

            c_ctr, c_cli, c_data, c_val, c_doc, c_nf, c_drive = st.columns(
                COLUNAS_GERADOS, vertical_alignment="center"
            )
            c_ctr.markdown(
                f"<div class='celula-nome'>{texto_seguro(ctr.id)}"
                f"<div class='celula-sub'>Ref. {texto_seguro(ctr.orcamento_id)}</div></div>",
                unsafe_allow_html=True,
            )
            c_cli.markdown(
                f"<div class='celula'>{texto_seguro(nome_cliente)}</div>",
                unsafe_allow_html=True,
            )
            c_data.markdown(
                f"<div class='celula'>{formatar_data(ctr.data_contrato)}</div>",
                unsafe_allow_html=True,
            )
            c_val.markdown(
                f"<div class='celula-forte'>{formatar_moeda(ctr.valor_total)}</div>",
                unsafe_allow_html=True,
            )
            c_doc.markdown(
                f"<div class='celula-arquivo'>{texto_seguro(ctr.nome_contrato)}</div>",
                unsafe_allow_html=True,
            )
            c_nf.markdown(
                f"<div class='celula-arquivo'>{texto_seguro(ctr.nome_nota_fiscal)}</div>",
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
    """Monta a página de contratos e Nota Fiscal."""
    servico = obter_servico()
    exigir_login(servico)
    servico.garantir_tabela("contratos", CABECALHO_CONTRATOS)

    aplicar_css_pagina()
    st.markdown(CSS_CONTRATOS, unsafe_allow_html=True)

    if "aviso" in st.session_state:
        st.success(st.session_state.pop("aviso"))

    orcamentos = carregar_orcamentos(servico)
    itens = carregar_itens(servico)
    clientes = carregar_clientes(servico)
    contratos = carregar_contratos(servico)

    mapa_clientes = {c.id: c for c in clientes}
    aprovados = [
        o for o in orcamentos if o.ativo and o.status.lower() == "aprovado"
    ]

    desenhar_cabecalho()
    desenhar_pendentes(aprovados, mapa_clientes, itens)
    st.write("")
    desenhar_gerados(contratos, mapa_clientes)
    st.caption("SofiM · Gestão para quem transforma.")


main()
