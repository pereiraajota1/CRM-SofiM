"""Serviço de autenticação: hash de senha, login, cadastro e proteção de páginas."""
import hashlib
import hmac
import secrets
from datetime import date

import streamlit as st

from crm_sofim.models.usuario import Usuario
from crm_sofim.services.sheets_service import SheetsService

OPCOES_PERFIL = {
    "gestao": "Gestão",
    "financeiro": "Financeiro",
    "operacao": "Operação / Membro",
}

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
.rodape-login {
    text-align: center; color: #6e6e73; font-size: 13px; margin-top: 24px;
}
</style>
"""


def gerar_hash_senha(senha: str) -> str:
    """Cria um hash seguro com salt aleatório (formato: salt$hash)."""
    if len(senha) < 4:
        raise ValueError("A senha deve ter pelo menos 4 caracteres.")
    salt = secrets.token_hex(16)
    chave = hashlib.pbkdf2_hmac(
        "sha256", senha.encode("utf-8"), salt.encode("utf-8"), 100_000
    )
    return f"{salt}${chave.hex()}"


def verificar_senha(senha_digitada: str, senha_armazenada: str) -> bool:
    """Compara a senha digitada com o hash salvo na planilha."""
    if "$" not in senha_armazenada:
        return False
    salt, hash_salvo = senha_armazenada.split("$", 1)
    chave = hashlib.pbkdf2_hmac(
        "sha256", senha_digitada.encode("utf-8"), salt.encode("utf-8"), 100_000
    )
    return hmac.compare_digest(chave.hex(), hash_salvo)


def _proximo_id_usuario(servico: SheetsService) -> str:
    """Gera o próximo código de usuário, por exemplo USR-001."""
    numeros = []
    for registro in servico.listar("usuarios"):
        partes = str(registro.get("id", "")).split("-")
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


def encerrar_sessao() -> None:
    """Limpa a sessão e volta para a tela de login."""
    for chave in (
        "logado",
        "usuario_id",
        "usuario_nome",
        "usuario_email",
        "usuario_equipe",
        "usuario_perfil",
    ):
        st.session_state.pop(chave, None)
    st.rerun()


def autenticar(servico: SheetsService, email: str, senha: str) -> Usuario:
    """Valida e-mail e senha na aba 'usuarios' e retorna o Usuario."""
    email_limpo = email.strip().lower()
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
    servico: SheetsService,
    nome: str,
    email: str,
    senha: str,
    confirmar_senha: str,
    perfil: str,
) -> Usuario:
    """Valida, cria o hash da senha e salva o novo usuário na planilha."""
    if senha != confirmar_senha:
        raise ValueError("As senhas não coincidem.")

    email_limpo = email.strip().lower()
    for linha in servico.listar("usuarios"):
        if str(linha.get("email", "")).strip().lower() == email_limpo:
            raise ValueError("Já existe uma conta cadastrada com este e-mail.")

    novo_usuario = Usuario(
        id=_proximo_id_usuario(servico),
        nome=nome,
        email=email_limpo,
        senha_hash=gerar_hash_senha(senha),
        equipe="Equipe SofiM",
        perfil=perfil,
        ativo=True,
        data_cadastro=date.today(),
    )
    servico.inserir("usuarios", novo_usuario.to_dict())
    return novo_usuario


def tela_login(servico: SheetsService) -> None:
    """Desenha a tela de acesso com abas de Entrar e Criar conta."""
    st.markdown(CSS_LOGIN, unsafe_allow_html=True)
    st.markdown(
        "<div class='cabecalho-login'>"
        "<div class='marca'>SofiM<em>.</em></div>"
        "<h1>Bem-vindo de volta</h1>"
        "<p>Entre com sua conta ou cadastre-se para acessar o CRM.</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    aba_entrar, aba_cadastrar = st.tabs(["Entrar", "Criar conta"])

    with aba_entrar:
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

    with aba_cadastrar:
        with st.form("form_cadastro_usuario"):
            nome = st.text_input("Nome completo", placeholder="Ex.: Maria Dias")
            email_cad = st.text_input("E-mail", placeholder="maria@exemplo.com")
            perfil = st.selectbox(
                "Área de atuação",
                options=list(OPCOES_PERFIL.keys()),
                format_func=lambda k: OPCOES_PERFIL[k],
            )
            senha_cad = st.text_input("Senha", type="password")
            senha_conf = st.text_input("Confirmar senha", type="password")
            cadastrar = st.form_submit_button(
                "Criar conta e entrar", type="primary", use_container_width=True
            )
        if cadastrar:
            try:
                usuario = cadastrar_usuario(
                    servico, nome, email_cad, senha_cad, senha_conf, perfil
                )
                _iniciar_sessao(usuario)
                st.rerun()
            except ValueError as erro:
                st.error(str(erro))

    st.markdown(
        "<div class='rodape-login'>SofiM · Gestão para quem transforma.</div>",
        unsafe_allow_html=True,
    )


def exigir_login(servico: SheetsService) -> None:
    """Bloqueia qualquer página até que o login seja feito."""
    if not st.session_state.get("logado"):
        tela_login(servico)
        st.stop()
