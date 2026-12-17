"""Modelo de domínio para usuários com acesso ao CRM SofiM."""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date

from crm_sofim.models._conversoes import (
    data_para_iso,
    para_bool,
    para_data_opcional,
    texto_limpo,
)

PERFIS_USUARIO = frozenset({"gestao", "financeiro", "operacao"})


@dataclass
class Usuario:
    """Representa um integrante da equipe com acesso ao CRM."""

    id: str
    nome: str
    email: str
    senha_hash: str
    equipe: str = "Equipe Sofim"
    perfil: str = "operacao"
    ativo: bool = True
    data_cadastro: date | None = None

    def __post_init__(self) -> None:
        self.id = texto_limpo(self.id)
        self.nome = texto_limpo(self.nome)
        self.email = texto_limpo(self.email).lower()
        self.senha_hash = texto_limpo(self.senha_hash)
        self.equipe = texto_limpo(self.equipe) or "Equipe SofiM"
        self.perfil = texto_limpo(self.perfil).lower() or "operacao"
        self.ativo = para_bool(self.ativo, padrao=True)
        self.data_cadastro = para_data_opcional(self.data_cadastro) or date.today()
        self.validar()

    def validar(self) -> None:
        if not self.id:
            raise ValueError("O código do usuário é obrigatório.")
        if not self.nome:
            raise ValueError("O nome completo é obrigatório.")
        if not self.email or "@" not in self.email:
            raise ValueError("Informe um e-mail válido.")
        if not self.senha_hash:
            raise ValueError("A senha é obrigatória.")
        if self.perfil not in PERFIS_USUARIO:
            opcoes = ", ".join(sorted(PERFIS_USUARIO))
            raise ValueError(f"Perfil inválido ({self.perfil!r}). Escolha entre: {opcoes}.")

    def desativado(self) -> "Usuario":
        """Retorna cópia do usuário marcada como inativa (exclusão lógica)."""
        return replace(self, ativo=False)

    def to_dict(self) -> dict[str, object]:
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
    def from_dict(cls, dados: dict) -> "Usuario":
        return cls(
            id=dados.get("id", ""),
            nome=dados.get("nome", ""),
            email=dados.get("email", ""),
            senha_hash=dados.get("senha_hash", ""),
            equipe=dados.get("equipe", "Equipe SofiM"),
            perfil=dados.get("perfil", "operacao"),
            ativo=dados.get("ativo", True),
            data_cadastro=dados.get("data_cadastro"),
        )
