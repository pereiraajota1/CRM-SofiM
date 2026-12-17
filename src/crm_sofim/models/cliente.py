"""Modelo de domínio de Cliente do CRM SofiM."""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date

from crm_sofim.models._conversoes import data_iso, para_bool, texto_limpo


@dataclass
class Cliente:
    """Representa um cliente cadastrado no CRM SofiM."""

    id: str
    nome_empresa: str
    razao_social: str = ""
    telefone: str = ""
    email: str = ""
    whatsapp: str = ""
    instagram: str = ""
    acesso_perfil: bool = False
    responsavel: str = ""
    documento: str = ""
    rua: str = ""
    cidade: str = ""
    cep: str = ""
    ativo: bool = True
    data_cadastro: str = ""

    def __post_init__(self) -> None:
        self.id = texto_limpo(self.id)
        self.nome_empresa = texto_limpo(self.nome_empresa)
        self.razao_social = texto_limpo(self.razao_social)
        self.telefone = texto_limpo(self.telefone)
        self.email = texto_limpo(self.email).lower()
        self.whatsapp = texto_limpo(self.whatsapp)
        self.instagram = texto_limpo(self.instagram)
        self.acesso_perfil = para_bool(self.acesso_perfil, padrao=False)
        self.responsavel = texto_limpo(self.responsavel)
        self.documento = texto_limpo(self.documento)
        self.rua = texto_limpo(self.rua)
        self.cidade = texto_limpo(self.cidade)
        self.cep = texto_limpo(self.cep)
        self.ativo = para_bool(self.ativo, padrao=True)
        self.data_cadastro = data_iso(self.data_cadastro) or date.today().isoformat()
        self.validar()

    def validar(self) -> None:
        if not self.id:
            raise ValueError("O código do cliente é obrigatório.")
        if not self.nome_empresa:
            raise ValueError("O nome da empresa é obrigatório.")

    def desativado(self) -> "Cliente":
        """Retorna cópia do cliente marcada como inativa (exclusão lógica)."""
        return replace(self, ativo=False)

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "nome_empresa": self.nome_empresa,
            "razao_social": self.razao_social,
            "telefone": self.telefone,
            "email": self.email,
            "whatsapp": self.whatsapp,
            "instagram": self.instagram,
            "acesso_perfil": self.acesso_perfil,
            "responsavel": self.responsavel,
            "documento": self.documento,
            "rua": self.rua,
            "cidade": self.cidade,
            "cep": self.cep,
            "ativo": self.ativo,
            "data_cadastro": self.data_cadastro,
        }

    @classmethod
    def from_dict(cls, dados: dict) -> "Cliente":
        return cls(
            id=dados.get("id", ""),
            nome_empresa=dados.get("nome_empresa", ""),
            razao_social=dados.get("razao_social", ""),
            telefone=dados.get("telefone", ""),
            email=dados.get("email", ""),
            whatsapp=dados.get("whatsapp", ""),
            instagram=dados.get("instagram", ""),
            acesso_perfil=dados.get("acesso_perfil", False),
            responsavel=dados.get("responsavel", ""),
            documento=dados.get("documento", ""),
            rua=dados.get("rua", ""),
            cidade=dados.get("cidade", ""),
            cep=dados.get("cep", ""),
            ativo=dados.get("ativo", True),
            data_cadastro=dados.get("data_cadastro", ""),
        )
