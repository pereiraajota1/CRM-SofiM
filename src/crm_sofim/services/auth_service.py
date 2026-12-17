"""Serviço de autenticação: hash de senha, login, governança e proteção de páginas."""
from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import date

import streamlit as st

from crm_sofim.models.usuario import Usuario
from crm_sofim.services.repositorio import RepositorioBase
from crm_sofim.utils.validators import validar_email

OPCOES_PERFIL = {
    "gestao": "Gestão",
    "financeiro": "Financeiro",
    "operacao": "Operação / Membro",
}

MIN_TAMANHO_SENHA = 8

CSS_LOGIN = """
<style>
[data-testid="stSidebar"] { display: none; }
.block-container { max-width: 480px; padding-top: 3rem; }
.cabecalho-login { text-align: center; margin-bottom: 28px; }
.cabecalho-login .marca {
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Inter", system-ui, sans-serif;
    font-size: 46px;
    font-weight: 700;
    letter-spacing: -1.2px;
    line-height: 1;
    color: #0b2545;
    margin-bottom: 14px;
}
.cabecalho-login .marca em {
    color: #0066cc;
    font-style: normal;
}
.cabecalho-login h1 {
    margin: 0 0 6px 0;
    font-size: 24px;
    font-weight: 600;
    color: #1d1d1f;
}
.cabecalho-login p { margin: 0; color: #6e6e73; font-size: 15px; }
.aviso-acesso {
    text-align: center;
    color: #6e6e73;
    font-size: 12.5px;
    margin-top: 14px;
    line-height: 1.4;
}
.rodape-login {
    text-align: center; color: #6e6e73; font-size: 13px; margin-top: 24px;
}
</style>
"""


def email_valido(email: object) -> bool:
    """Validação básica de formato de e-mail (delega para utils.validators)."""
    return validar_email(email)


def gerar_hash_senha(senha: str) -> str:
    """Cria um hash seguro com salt aleatório (formato: salt$hash)."""
    if not isinstance(senha, str) or len(senha) < MIN_TAMANHO_SENHA:
        raise ValueError(
            f"A senha deve ter pelo menos {MIN_TAMANHO_SENHA} caracteres."
        )
    salt = secrets.token_hex(16)
    chave = hashlib.pbkdf2_hmac(
        "sha256", senha.encode("utf-8"), salt.encode("utf-8"), 100_000
    )
    return f"{salt}${chave.hex()}"


def verificar_senha(senha_digitada: str, senha_armazenada: str) -> bool:
    """Compara a senha digitada com o hash salvo no banco."""
    if not isinstance(senha_digitada, str) or not isinstance(senha_armazenada, str):
        return False
    if "$" not in senha_armazenada:
        return False
    salt, hash_salvo = senha_armazenada.split("$", 1)
    salt = salt.strip()
    hash_salvo = hash_salvo.strip().lower()
    if not salt or not hash_salvo:
        return False
    chave = hashlib.pbkdf2_hmac(
        "sha256", senha_digitada.encode("utf-8"), salt.encode("utf-8"), 100_000
    )
    return hmac.compare_digest(chave.hex(), hash_salvo)


def obter_super_admins() -> set[str]:
    """Lê a lista de e-mails de Admin principal em st.secrets['governanca']."""
    try:
        bruto = st.secrets.get("governanca", {}).get("super_admins", [])
    except Exception:
        return set()

    if isinstance(bruto, str):
        itens = bruto.split(",")
    else:
        try:
            itens = list(bruto)
        except TypeError:
            return set()

    return {str(e).strip().lower() for e in itens if str(e).strip()}


def eh_super_admin(email: str | None = None) -> bool:
    """Retorna True se o e-mail informado (ou da sessão) for Admin principal."""
    if email is None:
        if not st.session_state.get("logado"):
            return False
        alvo = str(st.session_state.get("usuario_email", "")).strip().lower()
    else:
        alvo = str(email).strip().lower()
    return bool(alvo and alvo in obter_super_admins())


def eh_admin() -> bool:
    """Retorna True se o usuário logado for Admin principal ou perfil 'gestao'."""
    if not st.session_state.get("logado"):
        return False
    perfil = str(st.session_state.get("usuario_perfil", "")).strip().lower()
    return perfil == "gestao" or eh_super_admin()


def _proximo_id_usuario(servico: RepositorioBase) -> str:
    """Gera o próximo código de usuário, por exemplo USR-001."""
    numeros = []
    for registro in servico.listar("usuarios"):
        partes = str(registro.get("id", "")).strip().split("-")
        if len(partes) == 2 and partes[1].isdigit():
            numeros.append(int(partes[1]))
    return f"USR-{max(numeros, default=0) + 1:03d}"


def _iniciar_sessao(usuario: Usuario) -> None:
    """Grava os dados do usuário logado no session_state."""
    st.session_state["logado"] = True
    st.session_state["usuario_id"] = usuario.id
    st.session_state["usuario_nome"] = usuario.nome
    st.session_state["usuario_email"] = usuario.email
    st.session_state["usuario_equipe"] = usuario.equipe
    st.session_state["usuario_perfil"] = usuario.perfil


def atualizar_sessao_usuario(
    usuario_id: str, nome: str, email: str, equipe: str, perfil: str
) -> None:
    """Atualiza o session_state se a pessoa editada for a mesma que está logada."""
    id_sessao = str(st.session_state.get("usuario_id", "")).strip()
    if id_sessao and id_sessao == str(usuario_id).strip():
        st.session_state["usuario_nome"] = str(nome).strip()
        st.session_state["usuario_email"] = str(email).strip().lower()
        st.session_state["usuario_equipe"] = str(equipe).strip()
        st.session_state["usuario_perfil"] = str(perfil).strip().lower()


def encerrar_sessao() -> None:
    """Limpa a sessão e volta para a tela de login."""
    for chave in (
        "logado",
        "usuario_id",
        "usuario_nome",
        "usuario_email",
        "usuario_equipe",
        "usuario_perfil",
        "aba_log_usuarios_pronta",
    ):
        st.session_state.pop(chave, None)
    st.rerun()


def autenticar(servico: RepositorioBase, email: str, senha: str) -> Usuario:
    """Valida e-mail e senha na tabela 'usuarios' e retorna o Usuario."""
    email_limpo = str(email or "").strip().lower()
    if not email_limpo or not senha:
        raise ValueError("Preencha e-mail e senha.")

    for linha in servico.listar("usuarios"):
        if str(linha.get("email", "")).strip().lower() == email_limpo:
            usuario = Usuario.from_dict(linha)
            if not usuario.ativo:
                raise ValueError("Este usuário está desativado.")
            if not verificar_senha(senha, usuario.senha_hash):
                raise ValueError("E-mail ou senha incorretos.")
            return usuario

    raise ValueError("E-mail ou senha incorretos.")


def cadastrar_usuario(
    servico: RepositorioBase,
    nome: str,
    email: str,
    senha: str,
    confirmar_senha: str,
    perfil: str,
    equipe: str = "Equipe SofiM",
    ativo: bool = True,
) -> Usuario:
    """Valida, cria o hash da senha e salva o novo usuário no banco."""
    nome_limpo = str(nome or "").strip()
    if not nome_limpo:
        raise ValueError("Informe o nome completo.")

    email_limpo = str(email or "").strip().lower()
    if not email_valido(email_limpo):
        raise ValueError("Informe um e-mail válido.")

    perfil_limpo = str(perfil or "").strip().lower()
    if perfil_limpo not in OPCOES_PERFIL:
        raise ValueError("Perfil de acesso inválido.")

    if senha != confirmar_senha:
        raise ValueError("As senhas não coincidem.")

    for linha in servico.listar("usuarios"):
        if str(linha.get("email", "")).strip().lower() == email_limpo:
            raise ValueError("Já existe uma conta cadastrada com este e-mail.")

    equipe_limpa = str(equipe or "").strip() or "Equipe SofiM"

    novo_usuario = Usuario(
        id=_proximo_id_usuario(servico),
        nome=nome_limpo,
        email=email_limpo,
        senha_hash=gerar_hash_senha(senha),
        equipe=equipe_limpa,
        perfil=perfil_limpo,
        ativo=ativo,
        data_cadastro=date.today(),
    )
    servico.inserir("usuarios", novo_usuario.to_dict())
    return novo_usuario


def tela_login(servico: RepositorioBase) -> None:
    """Desenha a tela de acesso restrito (sem auto-cadastro público)."""
    st.markdown(CSS_LOGIN, unsafe_allow_html=True)
    st.markdown(
        "<div class='cabecalho-login'>"
        "<div class='marca'>SofiM<em>.</em></div>"
        "<h1>Bem-vindo de volta</h1>"
        "<p>Entre com sua conta autorizada para acessar o CRM.</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        with st.form("form_login"):
            email = st.text_input("E-mail", placeholder="voce@exemplo.com")
            senha = st.text_input("Senha", type="password")
            entrar = st.form_submit_button(
                "Entrar", type="primary", use_container_width=True
            )
        if entrar:
            try:
                usuario = autenticar(servico, email, senha)
                _iniciar_sessao(usuario)
                st.rerun()
            except ValueError as erro:
                st.error(str(erro))

        st.markdown(
            "<div class='aviso-acesso'>"
            "Acesso restrito. Novos cadastros e redefinições de senha são "
            "realizados exclusivamente pela administração da SofiM."
            "</div>",
            unsafe_allow_html=True,
        )

    st.markdown(
        "<div class='rodape-login'>SofiM · Gestão para quem transforma.</div>",
        unsafe_allow_html=True,
    )


def exigir_login(servico: RepositorioBase) -> None:
    """Bloqueia qualquer página até que o login seja feito."""
    if not st.session_state.get("logado"):
        tela_login(servico)
        st.stop()


def exigir_admin(servico: RepositorioBase) -> None:
    """Exige login e valida permissão administrativa diretamente no banco."""
    exigir_login(servico)

    id_sessao = str(st.session_state.get("usuario_id", "")).strip()
    usuario_atual: Usuario | None = None

    for linha in servico.listar("usuarios"):
        if id_sessao and str(linha.get("id", "")).strip() == id_sessao:
            try:
                usuario_atual = Usuario.from_dict(linha)
            except ValueError:
                st.error("Cadastro de usuário inválido. Entre em contato com o suporte.")
                if st.button("Voltar ao login", key="btn_sair_invalido"):
                    encerrar_sessao()
                st.stop()
            break

    if usuario_atual is None:
        st.error("Sua conta não foi encontrada ou foi removida pela administração.")
        if st.button("Voltar ao login", key="btn_sair_removido"):
            encerrar_sessao()
        st.stop()

    if not usuario_atual.ativo:
        st.error("Sua conta foi desativada pela administração.")
        if st.button("Voltar ao login", key="btn_sair_desativado"):
            encerrar_sessao()
        st.stop()

    atualizar_sessao_usuario(
        usuario_atual.id,
        usuario_atual.nome,
        usuario_atual.email,
        usuario_atual.equipe,
        usuario_atual.perfil,
    )

    if not (eh_admin() or eh_super_admin(usuario_atual.email)):
        st.error(
            "Acesso restrito. Esta página é exclusiva para usuários autorizados "
            "(Gestão / Admin)."
        )
        st.stop()
