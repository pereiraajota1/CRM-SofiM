"""Modelo para usuários do sistema."""
from dataclasses import dataclass
from datetime import date

from crm_sofim.utils.serializers import data_para_iso, para_bool, para_data

PERFIS_USUARIO = {"gestao", "financeiro", "operacao"}


@dataclass
class Usuario:
    """Representa um integrante da equipe com acesso ao CRM."""

    id: str
    nome: str
    email: str
    senha_hash: str
    equipe: str = "Equipe Sofim"
    perfil: str = "gestao"
    ativo: bool = True
    data_cadastro: date | None = None

    def __post_init__(self) -> None:
        if not self.nome.strip():
            raise ValueError("O nome completo é obrigatório.")
        if not self.email.strip() or "@" not in self.email:
            raise ValueError("Informe um e-mail válido.")
        if not self.senha_hash.strip():
            raise ValueError("A senha é obrigatória.")

        self.nome = self.nome.strip()
        self.email = self.email.strip().lower()
        self.equipe = self.equipe.strip() or "Equipe Sofim"
        self.perfil = self.perfil.strip().lower()

        if self.perfil not in PERFIS_USUARIO:
            self.perfil = "gestao"

        if self.data_cadastro is None:
            self.data_cadastro = date.today()

    def to_dict(self) -> dict:
        """Converte o usuário para o formato da planilha Google Sheets."""
        return {
            "id": self.id,
            "nome": self.nome,
            "email": self.email,
            "senha_hash": self.senha_hash,
            "equipe": self.equipe,
            "perfil": self.perfil,
            "ativo": self.ativo,
            "data_cadastro": data_para_iso(self.data_cadastro),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Usuario":
        """Reconstrói um usuário a partir de uma linha da planilha."""
        return cls(
            id=str(data["id"]),
            nome=str(data["nome"]),
            email=str(data["email"]),
            senha_hash=str(data["senha_hash"]),
            equipe=str(data.get("equipe") or "Equipe Sofim"),
            perfil=str(data.get("perfil") or "gestao"),
            ativo=para_bool(data.get("ativo", True)),
            data_cadastro=para_data(data.get("data_cadastro")),
        )
