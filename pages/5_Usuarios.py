"""Página de gestão de usuários (Opção A) e auditoria do CRM SofiM."""
import html
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import gspread
import streamlit as st

from crm_sofim.services.auth_service import (
    MIN_TAMANHO_SENHA,
    OPCOES_PERFIL,
    atualizar_sessao_usuario,
    cadastrar_usuario,
    eh_super_admin,
    email_valido,
    exigir_admin,
    gerar_hash_senha,
    obter_super_admins,
)
from crm_sofim.services.sheets_service import SheetsService, limpar_cache
from crm_sofim.ui.tema import aplicar_tema

# ==============================================================================
# Configuração inicial, constantes e CSS
# ==============================================================================

aplicar_tema()

CABECALHO_LOG_USUARIOS = [
    "id",
    "data_hora",
    "ator_id",
    "ator_email",
    "ator_perfil",
    "acao",
    "alvo_id",
    "alvo_email",
    "detalhes",
]

ACOES_LOG = [
    "CRIOU_USUARIO",
    "EDITOU_CADASTRO",
    "MUDOU_PERFIL",
    "REDEFINIU_SENHA",
    "DESATIVOU",
    "REATIVOU",
    "TENTATIVA_NEGADA",
]

CLASSE_ACAO_LOG = {
    "CRIOU_USUARIO": "badge-verde",
    "EDITOU_CADASTRO": "badge-azul",
    "MUDOU_PERFIL": "badge-super",
    "REDEFINIU_SENHA": "badge-amarelo",
    "DESATIVOU": "badge-vermelho",
    "REATIVOU": "badge-verde",
    "TENTATIVA_NEGADA": "badge-vermelho",
}

COLUNAS_USUARIOS = [1.45, 1.55, 1.0, 1.05, 0.72, 0.85, 0.95]
ROTULOS_USUARIOS = ["Usuário", "E-mail", "Equipe", "Perfil", "Status", "Cadastro", ""]

COLUNAS_LOG = [1.05, 1.3, 1.0, 1.3, 2.0]
ROTULOS_LOG = ["Data / Hora", "Quem executou", "Ação", "Alvo", "Detalhes"]

CSS_USUARIOS = """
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
.celula {
    padding: 8px 0;
    font-size: 14px;
    color: #1d1d1f;
    overflow-wrap: anywhere;
    line-height: 1.3;
}
.celula-detalhe {
    padding: 8px 0;
    font-size: 13px;
    color: #424245;
    overflow-wrap: anywhere;
    line-height: 1.35;
}
.celula-nome {
    padding: 6px 0 6px 12px;
    font-size: 14px;
    color: #1d1d1f;
    font-weight: 600;
    line-height: 1.25;
}
.celula-sub { font-size: 12px; color: #6e6e73; font-weight: 400; }
.vazio { color: #6e6e73; padding: 20px 16px; font-size: 14px; }

.badge {
    display: inline-block;
    padding: 2px 9px;
    border-radius: 9999px;
    font-size: 11.5px;
    font-weight: 600;
    line-height: 1.5;
    white-space: nowrap;
}
.badge-super { background: #efe9ff; color: #5b21b6; }
.badge-azul { background: #e8f1fb; color: #0066cc; }
.badge-cinza { background: #f0f0f3; color: #6e6e73; }
.badge-verde { background: #e3f4e6; color: #1f7a3a; }
.badge-amarelo { background: #fff4d6; color: #8a6100; }
.badge-vermelho { background: #fde8e8; color: #b42318; }

.resumo-metricas {
    display: flex;
    flex-wrap: wrap;
    gap: 18px;
    font-size: 13px;
    color: #6e6e73;
    margin: 4px 0 14px 0;
}
.resumo-metricas strong { color: #1d1d1f; }

[class*="st-key-usr_edit_"] button,
[class*="st-key-usr_key_"] button,
[class*="st-key-usr_des_"] button,
[class*="st-key-usr_ati_"] button,
[class*="st-key-usr_lock_"] button,
[class*="st-key-atualizar_usuarios"] button,
[class*="st-key-atualizar_auditoria"] button {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 5px 5px !important;
    min-height: 32px !important;
    min-width: 0 !important;
    width: 100% !important;
    color: #6e6e73 !important;
    border-radius: 8px !important;
}
[class*="st-key-usr_edit_"] button:hover,
[class*="st-key-usr_key_"] button:hover,
[class*="st-key-atualizar_usuarios"] button:hover,
[class*="st-key-atualizar_auditoria"] button:hover {
    background: #e8f1fb !important;
    color: #0066cc !important;
}
[class*="st-key-usr_des_"] button:hover {
    background: #fde8e8 !important;
    color: #b42318 !important;
}
[class*="st-key-usr_ati_"] button:hover {
    background: #e3f4e6 !important;
    color: #1f7a3a !important;
}
[class*="st-key-usr_lock_"] button:disabled {
    opacity: 0.45 !important;
}
</style>
"""


# ==============================================================================
# Utilitários, planilha e auditoria
# ==============================================================================

@st.cache_resource
def obter_servico() -> SheetsService:
    """Abre a conexão com a planilha uma vez só e reaproveita."""
    return SheetsService()


def agora_local_str() -> str:
    """Devolve data/hora local (Bahia/Brasília, UTC-3) formatada para o log."""
    try:
        fuso = ZoneInfo("America/Bahia")
    except ZoneInfoNotFoundError:
        fuso = timezone(timedelta(hours=-3))
    return datetime.now(fuso).strftime("%Y-%m-%d %H:%M:%S")


def garantir_aba_log_usuarios(servico: SheetsService, forcar: bool = False) -> None:
    """Garante que a aba 'log_usuarios' exista com cabeçalho íntegro na linha 1."""
    if not forcar and st.session_state.get("aba_log_usuarios_pronta"):
        return

    try:
        ws = servico.planilha.worksheet("log_usuarios")
    except gspread.WorksheetNotFound:
        ws = servico.planilha.add_worksheet(
            title="log_usuarios", rows=500, cols=len(CABECALHO_LOG_USUARIOS)
        )
        ws.append_row(CABECALHO_LOG_USUARIOS, value_input_option="RAW")
        limpar_cache()
        st.session_state["aba_log_usuarios_pronta"] = True
        return

    cabecalho_bruto = ws.row_values(1)
    cabecalho_atual = [str(c).strip() for c in cabecalho_bruto]

    if not any(cabecalho_atual):
        if len(CABECALHO_LOG_USUARIOS) > ws.col_count:
            ws.add_cols(len(CABECALHO_LOG_USUARIOS) - ws.col_count)
        ws.update(values=[CABECALHO_LOG_USUARIOS], range_name="A1", raw=True)
        limpar_cache()
    else:
        faltantes = [c for c in CABECALHO_LOG_USUARIOS if c not in cabecalho_atual]
        if faltantes or cabecalho_atual != cabecalho_bruto:
            novo_cabecalho = cabecalho_atual + faltantes
            if len(novo_cabecalho) > ws.col_count:
                ws.add_cols(len(novo_cabecalho) - ws.col_count)
            ws.update(values=[novo_cabecalho], range_name="A1", raw=True)
            limpar_cache()

    st.session_state["aba_log_usuarios_pronta"] = True


def proximo_id_log(servico: SheetsService) -> str:
    """Gera o próximo código sequencial de auditoria (ex.: LOG-001)."""
    numeros = []
    for registro in servico.listar("log_usuarios"):
        partes = str(registro.get("id", "")).split("-")
        if len(partes) == 2 and partes[1].isdigit():
            numeros.append(int(partes[1]))
    return f"LOG-{max(numeros, default=0) + 1:03d}"


def ator_atual() -> tuple[str, str, str]:
    """Retorna (ator_id, ator_email, ator_perfil_log) da sessão atual."""
    ator_id = str(st.session_state.get("usuario_id", "")).strip()
    ator_email = str(st.session_state.get("usuario_email", "")).strip().lower()
    perfil_raw = str(st.session_state.get("usuario_perfil", "")).strip().lower()
    ator_perfil = "super_admin" if eh_super_admin(ator_email) else perfil_raw
    return ator_id, ator_email, ator_perfil


def registrar_log_usuario(
    servico: SheetsService,
    acao: str,
    alvo_id: str,
    alvo_email: str,
    detalhes: str,
) -> None:
    """Registra evento imutável em 'log_usuarios' sem nunca salvar senha ou hash."""
    try:
        garantir_aba_log_usuarios(servico)
        novo_id = proximo_id_log(servico)
    except gspread.WorksheetNotFound:
        garantir_aba_log_usuarios(servico, forcar=True)
        novo_id = proximo_id_log(servico)

    ator_id, ator_email, ator_perfil = ator_atual()
    servico.inserir(
        "log_usuarios",
        {
            "id": novo_id,
            "data_hora": agora_local_str(),
            "ator_id": ator_id,
            "ator_email": ator_email,
            "ator_perfil": ator_perfil,
            "acao": acao,
            "alvo_id": str(alvo_id).strip(),
            "alvo_email": str(alvo_email).strip().lower(),
            "detalhes": detalhes.strip(),
        },
    )


def texto_puro(valor: object) -> str:
    return "" if valor is None else str(valor).strip()


def texto_seguro(valor: object) -> str:
    texto = texto_puro(valor)
    return html.escape(texto) if texto else "—"


def esta_ativo(registro: dict) -> bool:
    return str(registro.get("ativo", True)).strip().lower() not in (
        "false",
        "0",
        "não",
        "nao",
    )


def formatar_data(valor: object) -> str:
    texto = texto_puro(valor)
    if not texto:
        return "—"
    try:
        return date.fromisoformat(texto[:10]).strftime("%d/%m/%Y")
    except ValueError:
        return html.escape(texto)


def formatar_data_hora(valor: object) -> str:
    texto = texto_puro(valor)
    if not texto:
        return "—"
    try:
        return datetime.strptime(texto[:19], "%Y-%m-%d %H:%M:%S").strftime(
            "%d/%m/%Y %H:%M:%S"
        )
    except ValueError:
        return html.escape(texto)


def rotulo_perfil(perfil: str, email: str) -> tuple[str, str]:
    """Devolve (texto_badge, classe_css) do perfil."""
    if eh_super_admin(email):
        return "Admin principal", "badge-super"
    p = perfil.strip().lower()
    if p == "gestao":
        return OPCOES_PERFIL["gestao"], "badge-azul"
    if p == "financeiro":
        return OPCOES_PERFIL["financeiro"], "badge-amarelo"
    if p == "operacao":
        return OPCOES_PERFIL["operacao"], "badge-cinza"
    return texto_puro(perfil) or "—", "badge-cinza"


def contar_admins_ativos(usuarios: list[dict]) -> int:
    return sum(
        1
        for u in usuarios
        if esta_ativo(u)
        and (
            texto_puro(u.get("perfil")).lower() == "gestao"
            or eh_super_admin(texto_puro(u.get("email")))
        )
    )


def permissoes_sobre_alvo(alvo: dict) -> dict[str, object]:
    """Define o que o usuário logado pode fazer sobre 'alvo' (Opção A)."""
    ator_id, _, _ = ator_atual()
    ator_super = eh_super_admin()

    alvo_id = texto_puro(alvo.get("id"))
    alvo_email = texto_puro(alvo.get("email")).lower()
    alvo_perfil = texto_puro(alvo.get("perfil")).lower()
    alvo_super = eh_super_admin(alvo_email)
    eh_proprio = alvo_id == ator_id

    if alvo_super:
        if ator_super:
            return {
                "editar": True,
                "editar_campos_plenos": True,
                "mudar_perfil": False,
                "senha": True,
                "toggle_ativo": False,
                "motivo": "Admin principal não pode ser rebaixado ou desativado pela interface.",
            }
        return {
            "editar": False,
            "editar_campos_plenos": False,
            "mudar_perfil": False,
            "senha": False,
            "toggle_ativo": False,
            "motivo": "Conta de Admin principal protegida.",
        }

    if alvo_perfil == "gestao" and not ator_super:
        if eh_proprio:
            return {
                "editar": True,
                "editar_campos_plenos": False,
                "mudar_perfil": False,
                "senha": True,
                "toggle_ativo": False,
                "motivo": "Você pode alterar apenas seu nome e sua senha.",
            }
        return {
            "editar": False,
            "editar_campos_plenos": False,
            "mudar_perfil": False,
            "senha": False,
            "toggle_ativo": False,
            "motivo": "Apenas o Admin principal gerencia outras contas de Gestão.",
        }

    return {
        "editar": True,
        "editar_campos_plenos": True,
        "mudar_perfil": ator_super and not eh_proprio,
        "senha": True,
        "toggle_ativo": not eh_proprio,
        "motivo": "" if not eh_proprio else "Você não pode alterar seu próprio perfil nem se desativar.",
    }


def _registrar_negacao(servico: SheetsService, alvo: dict, motivo: str) -> None:
    registrar_log_usuario(
        servico,
        "TENTATIVA_NEGADA",
        texto_puro(alvo.get("id")),
        texto_puro(alvo.get("email")),
        motivo,
    )


# ==============================================================================
# Modais
# ==============================================================================

@st.dialog("Novo usuário", width="medium")
def modal_novo_usuario(equipes_existentes: list[str]) -> None:
    servico = obter_servico()
    ator_super = eh_super_admin()
    perfis_permitidos = (
        list(OPCOES_PERFIL.keys())
        if ator_super
        else [p for p in OPCOES_PERFIL.keys() if p != "gestao"]
    )

    if equipes_existentes:
        st.caption("Equipes já usadas: " + ", ".join(equipes_existentes))

    with st.form("form_novo_usuario_admin"):
        nome = st.text_input("Nome completo", placeholder="Ex.: Maria Dias")
        email = st.text_input("E-mail", placeholder="maria@sofim.com.br")
        c1, c2 = st.columns(2)
        equipe = c1.text_input("Equipe / Área", value="Equipe SofiM")
        perfil = c2.selectbox(
            "Perfil de acesso",
            options=perfis_permitidos,
            index=(len(perfis_permitidos) - 1),
            format_func=lambda k: OPCOES_PERFIL[k],
        )
        c3, c4 = st.columns(2)
        senha = c3.text_input(
            f"Senha inicial (mín. {MIN_TAMANHO_SENHA} caracteres)", type="password"
        )
        conf = c4.text_input("Confirmar senha", type="password")

        if not ator_super:
            st.caption(
                "Na Opção A, apenas o Admin principal pode criar contas com perfil Gestão."
            )

        enviado = st.form_submit_button(
            "Criar usuário", type="primary", use_container_width=True
        )

    if enviado:
        if perfil == "gestao" and not ator_super:
            registrar_log_usuario(
                servico,
                "TENTATIVA_NEGADA",
                "—",
                email,
                "tentou criar conta com perfil gestao sem ser super_admin",
            )
            st.error("Apenas o Admin principal pode criar contas de Gestão.")
            return
        try:
            novo = cadastrar_usuario(
                servico=servico,
                nome=nome,
                email=email,
                senha=senha,
                confirmar_senha=conf,
                perfil=perfil,
                equipe=equipe,
                ativo=True,
            )
            registrar_log_usuario(
                servico,
                "CRIOU_USUARIO",
                novo.id,
                novo.email,
                f"perfil: {novo.perfil}; equipe: {novo.equipe}; ativo: TRUE",
            )
            limpar_cache()
            st.session_state["aviso"] = (
                f"Usuário {novo.nome} ({novo.id}) criado com sucesso. "
                "Envie a senha inicial por canal privado."
            )
            st.rerun()
        except Exception as erro:
            st.error(str(erro))


@st.dialog("Editar usuário", width="medium")
def modal_editar_usuario(alvo: dict, usuarios: list[dict], equipes_existentes: list[str]) -> None:
    servico = obter_servico()
    perms = permissoes_sobre_alvo(alvo)
    if not perms["editar"]:
        _registrar_negacao(servico, alvo, "tentou abrir edição sem permissão")
        st.error(str(perms["motivo"] or "Sem permissão para editar este usuário."))
        return

    alvo_id = texto_puro(alvo.get("id"))
    nome_atual = texto_puro(alvo.get("nome"))
    email_atual = texto_puro(alvo.get("email")).lower()
    equipe_atual = texto_puro(alvo.get("equipe")) or "Equipe SofiM"
    perfil_atual = texto_puro(alvo.get("perfil")).lower()
    alvo_super = eh_super_admin(email_atual)
    ator_id, _, _ = ator_atual()
    eh_proprio = alvo_id == ator_id

    st.markdown(
        f"**{texto_seguro(nome_atual)}** &nbsp;·&nbsp; `{texto_seguro(alvo_id)}`"
    )
    if equipes_existentes:
        st.caption("Equipes já usadas: " + ", ".join(equipes_existentes))

    opcoes_perfil_form = list(OPCOES_PERFIL.keys())
    idx_perfil = (
        opcoes_perfil_form.index(perfil_atual)
        if perfil_atual in opcoes_perfil_form
        else len(opcoes_perfil_form) - 1
    )

    with st.form(f"form_editar_usuario_{alvo_id}"):
        nome = st.text_input("Nome completo", value=nome_atual)
        email = st.text_input(
            "E-mail",
            value=email_atual,
            disabled=(not perms["editar_campos_plenos"]) or (alvo_super and eh_proprio),
            help=(
                "O e-mail do Admin principal é protegido aqui para evitar perda de acesso."
                if alvo_super and eh_proprio
                else ""
            ),
        )
        c1, c2 = st.columns(2)
        equipe = c1.text_input(
            "Equipe / Área",
            value=equipe_atual,
            disabled=not perms["editar_campos_plenos"],
        )
        perfil = c2.selectbox(
            "Perfil de acesso",
            options=opcoes_perfil_form,
            index=idx_perfil,
            format_func=lambda k: OPCOES_PERFIL[k],
            disabled=not perms["mudar_perfil"],
        )
        st.caption("Para redefinir a senha deste usuário, use o ícone de chave na tabela.")
        enviado = st.form_submit_button(
            "Salvar alterações", type="primary", use_container_width=True
        )

    if enviado:
        nome_novo = nome.strip()
        email_novo = email.strip().lower() if perms["editar_campos_plenos"] else email_atual
        equipe_nova = (
            equipe.strip() if perms["editar_campos_plenos"] else equipe_atual
        ) or "Equipe SofiM"
        perfil_novo = perfil if perms["mudar_perfil"] else perfil_atual

        if not nome_novo:
            st.error("Informe o nome completo.")
            return
        if not email_valido(email_novo):
            st.error("Informe um e-mail válido.")
            return
        if alvo_super and eh_proprio and email_novo != email_atual:
            st.error(
                "Não é possível trocar o próprio e-mail de Admin principal pela interface."
            )
            return

        for u in usuarios:
            if (
                texto_puro(u.get("id")) != alvo_id
                and texto_puro(u.get("email")).lower() == email_novo
            ):
                st.error("Já existe outro usuário cadastrado com este e-mail.")
                return

        # Dupla checagem Opção A para mudança de perfil
        if perfil_novo != perfil_atual:
            if not eh_super_admin():
                _registrar_negacao(
                    servico, alvo, f"tentou mudar perfil para {perfil_novo} sem ser super_admin"
                )
                st.error("Apenas o Admin principal pode alterar perfis de acesso.")
                return
            if perfil_atual == "gestao" and perfil_novo != "gestao":
                if esta_ativo(alvo) and contar_admins_ativos(usuarios) <= 1:
                    st.error("Não é possível rebaixar o último administrador ativo.")
                    return

        alteracoes_cadastro = []
        if nome_novo != nome_atual:
            alteracoes_cadastro.append(f"nome: {nome_atual} -> {nome_novo}")
        if email_novo != email_atual:
            alteracoes_cadastro.append(f"email: {email_atual} -> {email_novo}")
        if equipe_nova != equipe_atual:
            alteracoes_cadastro.append(f"equipe: {equipe_atual} -> {equipe_nova}")

        if not alteracoes_cadastro and perfil_novo == perfil_atual:
            st.info("Nenhuma alteração realizada.")
            return

        try:
            servico.atualizar(
                "usuarios",
                alvo_id,
                {
                    "nome": nome_novo,
                    "email": email_novo,
                    "equipe": equipe_nova,
                    "perfil": perfil_novo,
                },
            )
            atualizar_sessao_usuario(alvo_id, nome_novo, email_novo, equipe_nova, perfil_novo)

            if alteracoes_cadastro:
                registrar_log_usuario(
                    servico,
                    "EDITOU_CADASTRO",
                    alvo_id,
                    email_novo,
                    "; ".join(alteracoes_cadastro),
                )
            if perfil_novo != perfil_atual:
                registrar_log_usuario(
                    servico,
                    "MUDOU_PERFIL",
                    alvo_id,
                    email_novo,
                    f"perfil: {perfil_atual} -> {perfil_novo}",
                )

            limpar_cache()
            st.session_state["aviso"] = f"Cadastro de {nome_novo} ({alvo_id}) atualizado."
            st.rerun()
        except Exception as erro:
            st.error(str(erro))


@st.dialog("Redefinir senha", width="small")
def modal_redefinir_senha(alvo: dict) -> None:
    servico = obter_servico()
    perms = permissoes_sobre_alvo(alvo)
    if not perms["senha"]:
        _registrar_negacao(servico, alvo, "tentou redefinir senha sem permissão")
        st.error(str(perms["motivo"] or "Sem permissão para redefinir esta senha."))
        return

    alvo_id = texto_puro(alvo.get("id"))
    alvo_nome = texto_puro(alvo.get("nome"))
    alvo_email = texto_puro(alvo.get("email")).lower()

    st.markdown(
        f"Definir nova senha para **{texto_seguro(alvo_nome)}** ({texto_seguro(alvo_email)})."
    )
    st.caption(
        "A senha atual não é exibida nem salva no log de auditoria. "
        "Envie a nova senha ao usuário por canal privado."
    )

    with st.form(f"form_senha_{alvo_id}"):
        nova = st.text_input(
            f"Nova senha (mín. {MIN_TAMANHO_SENHA} caracteres)", type="password"
        )
        conf = st.text_input("Confirmar nova senha", type="password")
        enviado = st.form_submit_button(
            "Atualizar senha", type="primary", use_container_width=True
        )

    if enviado:
        if nova != conf:
            st.error("As senhas não coincidem.")
            return
        try:
            novo_hash = gerar_hash_senha(nova)
            servico.atualizar("usuarios", alvo_id, {"senha_hash": novo_hash})
            registrar_log_usuario(
                servico,
                "REDEFINIU_SENHA",
                alvo_id,
                alvo_email,
                "senha redefinida (valor não registrado)",
            )
            limpar_cache()
            st.session_state["aviso"] = (
                f"Senha de {alvo_nome} ({alvo_id}) atualizada com sucesso."
            )
            st.rerun()
        except Exception as erro:
            st.error(str(erro))


@st.dialog("Alterar status de acesso", width="small")
def modal_toggle_ativo(alvo: dict, usuarios: list[dict]) -> None:
    servico = obter_servico()
    perms = permissoes_sobre_alvo(alvo)
    if not perms["toggle_ativo"]:
        _registrar_negacao(servico, alvo, "tentou alterar status ativo sem permissão")
        st.error(str(perms["motivo"] or "Sem permissão para alterar este status."))
        return

    alvo_id = texto_puro(alvo.get("id"))
    alvo_nome = texto_puro(alvo.get("nome"))
    alvo_email = texto_puro(alvo.get("email")).lower()
    alvo_perfil = texto_puro(alvo.get("perfil")).lower()
    ativo_atual = esta_ativo(alvo)
    novo_ativo = not ativo_atual

    if ativo_atual:
        st.markdown(
            f"Desativar o acesso de **{texto_seguro(alvo_nome)}** (`{texto_seguro(alvo_email)}`)?"
        )
        st.caption(
            "O usuário perde o acesso ao CRM imediatamente, mas o histórico permanece na planilha."
        )
        rotulo_btn = "Confirmar desativação"
    else:
        st.markdown(
            f"Reativar o acesso de **{texto_seguro(alvo_nome)}** (`{texto_seguro(alvo_email)}`)?"
        )
        rotulo_btn = "Confirmar reativação"

    if st.button(rotulo_btn, type="primary", use_container_width=True, key=f"conf_tog_{alvo_id}"):
        if not novo_ativo and alvo_perfil == "gestao" and contar_admins_ativos(usuarios) <= 1:
            st.error("Não é possível desativar o último administrador ativo.")
            return
        try:
            servico.atualizar("usuarios", alvo_id, {"ativo": novo_ativo})
            registrar_log_usuario(
                servico,
                "REATIVOU" if novo_ativo else "DESATIVOU",
                alvo_id,
                alvo_email,
                f"ativo: {str(ativo_atual).upper()} -> {str(novo_ativo).upper()}",
            )
            limpar_cache()
            acao_txt = "reativado" if novo_ativo else "desativado"
            st.session_state["aviso"] = f"Usuário {alvo_nome} ({alvo_id}) {acao_txt}."
            st.rerun()
        except Exception as erro:
            st.error(str(erro))


# ==============================================================================
# Componentes da interface
# ==============================================================================

def desenhar_cabecalho() -> None:
    st.markdown(
        "<div class='cabecalho-pagina'><div class='sobretitulo'>"
        "Governança</div><h1>Usuários</h1>"
        "<p>Gerencie cadastros, áreas, perfis de acesso e redefinição de senhas da equipe SofiM.</p>"
        "</div>",
        unsafe_allow_html=True,
    )


def desenhar_tabela_cabecalho(colunas: list[float], rotulos: list[str]) -> None:
    colunas_html = "".join(
        f"<div style='flex:{peso};'>{rotulo}</div>"
        for peso, rotulo in zip(colunas, rotulos)
    )
    st.markdown(
        f"<div class='cabecalho-tabela'>{colunas_html}</div>",
        unsafe_allow_html=True,
    )


def desenhar_aba_usuarios(usuarios: list[dict]) -> None:
    servico = obter_servico()
    equipes_existentes = sorted(
        {texto_puro(u.get("equipe")) for u in usuarios if texto_puro(u.get("equipe"))}
    )

    ativos_qtd = sum(1 for u in usuarios if esta_ativo(u))
    admins_qtd = contar_admins_ativos(usuarios)
    inativos_qtd = len(usuarios) - ativos_qtd

    with st.container(border=True):
        c_tit, c_ref, c_novo = st.columns([3.0, 0.35, 1.35], vertical_alignment="center")
        c_tit.markdown("**Contas cadastradas**")
        if c_ref.button(
            "",
            icon=":material/refresh:",
            key="atualizar_usuarios",
            help="Atualizar lista de usuários",
        ):
            limpar_cache()
            st.rerun()
        if c_novo.button(
            "Novo usuário",
            icon=":material/person_add:",
            type="primary",
            use_container_width=True,
            key="btn_novo_usuario",
        ):
            modal_novo_usuario(equipes_existentes)

        st.markdown(
            f"<div class='resumo-metricas'>"
            f"<span>Total: <strong>{len(usuarios)}</strong></span>"
            f"<span>Ativos: <strong>{ativos_qtd}</strong></span>"
            f"<span>Desativados: <strong>{inativos_qtd}</strong></span>"
            f"<span>Admins ativos: <strong>{admins_qtd}</strong></span>"
            f"</div>",
            unsafe_allow_html=True,
        )

        f1, f2, f3 = st.columns([2.2, 1.2, 1.0])
        busca = f1.text_input(
            "Buscar",
            placeholder="Buscar por nome, e-mail, ID ou equipe",
            label_visibility="collapsed",
            key="busca_usuarios",
        )
        filtro_perfil = f2.selectbox(
            "Perfil",
            options=["todos"] + list(OPCOES_PERFIL.keys()),
            format_func=lambda k: "Todos os perfis" if k == "todos" else OPCOES_PERFIL[k],
            label_visibility="collapsed",
            key="filtro_perfil_usr",
        )
        filtro_status = f3.selectbox(
            "Status",
            options=["todos", "ativos", "desativados"],
            format_func=lambda k: {
                "todos": "Todos os status",
                "ativos": "Somente ativos",
                "desativados": "Desativados",
            }[k],
            label_visibility="collapsed",
            key="filtro_status_usr",
        )

        filtrados = list(usuarios)
        termo = busca.strip().lower()
        if termo:
            filtrados = [
                u
                for u in filtrados
                if termo in texto_puro(u.get("id")).lower()
                or termo in texto_puro(u.get("nome")).lower()
                or termo in texto_puro(u.get("email")).lower()
                or termo in texto_puro(u.get("equipe")).lower()
            ]
        if filtro_perfil != "todos":
            filtrados = [
                u for u in filtrados if texto_puro(u.get("perfil")).lower() == filtro_perfil
            ]
        if filtro_status == "ativos":
            filtrados = [u for u in filtrados if esta_ativo(u)]
        elif filtro_status == "desativados":
            filtrados = [u for u in filtrados if not esta_ativo(u)]

        desenhar_tabela_cabecalho(COLUNAS_USUARIOS, ROTULOS_USUARIOS)

        if not filtrados:
            st.markdown(
                "<div class='vazio'>Nenhum usuário encontrado com os filtros atuais.</div>",
                unsafe_allow_html=True,
            )
            return

        ator_id, _, _ = ator_atual()

        for u in filtrados:
            uid = texto_puro(u.get("id"))
            nome = texto_puro(u.get("nome"))
            email = texto_puro(u.get("email")).lower()
            equipe = texto_puro(u.get("equipe"))
            perfil = texto_puro(u.get("perfil")).lower()
            ativo = esta_ativo(u)
            voce_tag = " · você" if uid == ator_id else ""

            rot_perfil, cls_perfil = rotulo_perfil(perfil, email)
            rot_status, cls_status = (
                ("Ativo", "badge-verde") if ativo else ("Desativado", "badge-vermelho")
            )
            perms = permissoes_sobre_alvo(u)

            c_usr, c_em, c_eq, c_pf, c_st, c_dt, c_ac = st.columns(
                COLUNAS_USUARIOS, vertical_alignment="center"
            )
            c_usr.markdown(
                f"<div class='celula-nome'>{texto_seguro(nome)}"
                f"<div class='celula-sub'>{texto_seguro(uid)}{voce_tag}</div></div>",
                unsafe_allow_html=True,
            )
            c_em.markdown(
                f"<div class='celula'>{texto_seguro(email)}</div>",
                unsafe_allow_html=True,
            )
            c_eq.markdown(
                f"<div class='celula'>{texto_seguro(equipe)}</div>",
                unsafe_allow_html=True,
            )
            c_pf.markdown(
                f"<span class='badge {cls_perfil}'>{texto_seguro(rot_perfil)}</span>",
                unsafe_allow_html=True,
            )
            c_st.markdown(
                f"<span class='badge {cls_status}'>{rot_status}</span>",
                unsafe_allow_html=True,
            )
            c_dt.markdown(
                f"<div class='celula'>{formatar_data(u.get('data_cadastro'))}</div>",
                unsafe_allow_html=True,
            )
            with c_ac:
                if not perms["editar"] and not perms["senha"] and not perms["toggle_ativo"]:
                    st.button(
                        "",
                        icon=":material/lock:",
                        key=f"usr_lock_{uid}",
                        help=str(perms["motivo"]),
                        disabled=True,
                    )
                else:
                    b_ed, b_pw, b_tg = st.columns(3, gap="small")
                    if b_ed.button(
                        "",
                        icon=":material/edit:",
                        key=f"usr_edit_{uid}",
                        help="Editar cadastro",
                    ):
                        modal_editar_usuario(u, usuarios, equipes_existentes)
                    if b_pw.button(
                        "",
                        icon=":material/key:",
                        key=f"usr_key_{uid}",
                        help="Redefinir senha",
                    ):
                        modal_redefinir_senha(u)
                    if perms["toggle_ativo"]:
                        if ativo:
                            if b_tg.button(
                                "",
                                icon=":material/person_off:",
                                key=f"usr_des_{uid}",
                                help="Desativar usuário",
                            ):
                                modal_toggle_ativo(u, usuarios)
                        else:
                            if b_tg.button(
                                "",
                                icon=":material/check_circle:",
                                key=f"usr_ati_{uid}",
                                help="Reativar usuário",
                            ):
                                modal_toggle_ativo(u, usuarios)
                    else:
                        b_tg.button(
                            "",
                            icon=":material/lock:",
                            key=f"usr_lock_{uid}",
                            help=str(perms["motivo"]),
                            disabled=True,
                        )


def desenhar_aba_auditoria(servico: SheetsService) -> None:
    """Visão somente leitura da aba 'log_usuarios' (exclusiva do Admin principal)."""
    with st.container(border=True):
        c_tit, c_ref = st.columns([4.65, 0.35], vertical_alignment="center")
        c_tit.markdown("**Auditoria de usuários (`log_usuarios`)**")
        if c_ref.button(
            "",
            icon=":material/refresh:",
            key="atualizar_auditoria",
            help="Atualizar log de auditoria",
        ):
            limpar_cache()
            garantir_aba_log_usuarios(servico, forcar=True)
            st.rerun()

        st.caption(
            "Registro somente leitura de criações, edições, mudanças de perfil, "
            "redefinições de senha, ativações/desativações e tentativas negadas. "
            "Senhas e hashes nunca são gravados."
        )

        logs = [
            l for l in servico.listar("log_usuarios") if texto_puro(l.get("id"))
        ]
        logs.sort(
            key=lambda l: (texto_puro(l.get("data_hora")), texto_puro(l.get("id"))),
            reverse=True,
        )

        atores = sorted(
            {texto_puro(l.get("ator_email")).lower() for l in logs if texto_puro(l.get("ator_email"))}
        )

        f1, f2, f3, f4 = st.columns([1.8, 1.15, 0.95, 1.2])
        busca = f1.text_input(
            "Buscar log",
            placeholder="E-mail, ID (USR/LOG) ou detalhe",
            label_visibility="collapsed",
            key="busca_log_usr",
        )
        filtro_acao = f2.selectbox(
            "Ação",
            options=["todas"] + ACOES_LOG,
            format_func=lambda k: "Todas as ações" if k == "todas" else k,
            label_visibility="collapsed",
            key="filtro_acao_log",
        )
        filtro_periodo = f3.selectbox(
            "Período",
            options=["7", "30", "tudo"],
            format_func=lambda k: {
                "7": "Últimos 7 dias",
                "30": "Últimos 30 dias",
                "tudo": "Todo período",
            }[k],
            label_visibility="collapsed",
            key="filtro_periodo_log",
        )
        filtro_ator = f4.selectbox(
            "Quem executou",
            options=["todos"] + atores,
            format_func=lambda k: "Qualquer autor" if k == "todos" else k,
            label_visibility="collapsed",
            key="filtro_ator_log",
        )

        filtrados = list(logs)
        termo = busca.strip().lower()
        if termo:
            filtrados = [
                l
                for l in filtrados
                if termo in texto_puro(l.get("id")).lower()
                or termo in texto_puro(l.get("ator_email")).lower()
                or termo in texto_puro(l.get("alvo_id")).lower()
                or termo in texto_puro(l.get("alvo_email")).lower()
                or termo in texto_puro(l.get("detalhes")).lower()
            ]
        if filtro_acao != "todas":
            filtrados = [
                l for l in filtrados if texto_puro(l.get("acao")) == filtro_acao
            ]
        if filtro_ator != "todos":
            filtrados = [
                l
                for l in filtrados
                if texto_puro(l.get("ator_email")).lower() == filtro_ator
            ]
        if filtro_periodo != "tudo":
            limite = date.today() - timedelta(days=int(filtro_periodo))
            tmp = []
            for l in filtrados:
                dh = texto_puro(l.get("data_hora"))
                try:
                    dt_log = date.fromisoformat(dh[:10])
                    if dt_log >= limite:
                        tmp.append(l)
                except ValueError:
                    tmp.append(l)
            filtrados = tmp

        desenhar_tabela_cabecalho(COLUNAS_LOG, ROTULOS_LOG)

        if not filtrados:
            st.markdown(
                "<div class='vazio'>Nenhum evento registrado para os filtros atuais.</div>",
                unsafe_allow_html=True,
            )
            return

        for l in filtrados:
            acao = texto_puro(l.get("acao"))
            cls_acao = CLASSE_ACAO_LOG.get(acao, "badge-cinza")
            c_dh, c_at, c_ac, c_al, c_dt = st.columns(
                COLUNAS_LOG, vertical_alignment="center"
            )
            c_dh.markdown(
                f"<div class='celula-nome'>{formatar_data_hora(l.get('data_hora'))}"
                f"<div class='celula-sub'>{texto_seguro(l.get('id'))}</div></div>",
                unsafe_allow_html=True,
            )
            c_at.markdown(
                f"<div class='celula'>{texto_seguro(l.get('ator_email'))}"
                f"<div class='celula-sub'>{texto_seguro(l.get('ator_perfil'))}</div></div>",
                unsafe_allow_html=True,
            )
            c_ac.markdown(
                f"<span class='badge {cls_acao}'>{texto_seguro(acao)}</span>",
                unsafe_allow_html=True,
            )
            c_al.markdown(
                f"<div class='celula'>{texto_seguro(l.get('alvo_email'))}"
                f"<div class='celula-sub'>{texto_seguro(l.get('alvo_id'))}</div></div>",
                unsafe_allow_html=True,
            )
            c_dt.markdown(
                f"<div class='celula-detalhe'>{texto_seguro(l.get('detalhes'))}</div>",
                unsafe_allow_html=True,
            )


# ==============================================================================
# Ponto de entrada
# ==============================================================================

def main() -> None:
    servico = obter_servico()
    exigir_admin(servico)
    garantir_aba_log_usuarios(servico)

    st.markdown(CSS_USUARIOS, unsafe_allow_html=True)

    if "aviso" in st.session_state:
        st.success(st.session_state.pop("aviso"))

    desenhar_cabecalho()

    if not obter_super_admins():
        st.warning(
            "O bloco `[governanca]` com `super_admins` ainda não está configurado nos "
            "Secrets. Até configurar, nenhuma conta terá acesso à aba **Auditoria** nem "
            "poderá promover ou gerenciar contas de **Gestão**."
        )

    usuarios = [
        u for u in servico.listar("usuarios") if texto_puro(u.get("id"))
    ]

    if eh_super_admin():
        aba_usr, aba_log = st.tabs(["Usuários", "Auditoria"])
        with aba_usr:
            desenhar_aba_usuarios(usuarios)
        with aba_log:
            desenhar_aba_auditoria(servico)
    else:
        desenhar_aba_usuarios(usuarios)

    st.caption("SofiM · Gestão para quem transforma.")


main()
