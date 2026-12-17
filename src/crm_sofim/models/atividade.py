"""Modelo de domínio para atividades entregáveis de um contrato."""
from __future__ import annotations

from dataclasses import dataclass

from crm_sofim.models._conversoes import para_int, texto_limpo


@dataclass
class Atividade:
    """Serviço incluído em um contrato, com controle do que já foi entregue."""

    id: str
    contrato_id: str
    descricao: str
    quantidade_contratada: int
    quantidade_entregue: int = 0

    def __post_init__(self) -> None:
        self.id = texto_limpo(self.id)
        self.contrato_id = texto_limpo(self.contrato_id)
        self.descricao = texto_limpo(self.descricao)
        self.quantidade_contratada = para_int(self.quantidade_contratada, padrao=0)
        self.quantidade_entregue = para_int(self.quantidade_entregue, padrao=0)
        self.validar()

    def validar(self) -> None:
        if not self.id:
            raise ValueError("O código da atividade é obrigatório.")
        if not self.contrato_id:
            raise ValueError("O ID do contrato é obrigatório.")
        if not self.descricao:
            raise ValueError("A descrição da atividade é obrigatória.")
        if self.quantidade_contratada < 1:
            raise ValueError("A quantidade contratada deve ser pelo menos 1.")
        if self.quantidade_entregue < 0:
            raise ValueError("A quantidade entregue não pode ser negativa.")
        if self.quantidade_entregue > self.quantidade_contratada:
            raise ValueError("A quantidade entregue não pode passar da contratada.")

    @property
    def quantidade_pendente(self) -> int:
        """Quanto ainda falta entregar."""
        return self.quantidade_contratada - self.quantidade_entregue

    @property
    def concluida(self) -> bool:
        """True quando tudo que foi contratado já foi entregue."""
        return self.quantidade_pendente == 0

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "contrato_id": self.contrato_id,
            "descricao": self.descricao,
            "quantidade_contratada": self.quantidade_contratada,
            "quantidade_entregue": self.quantidade_entregue,
        }

    @classmethod
    def from_dict(cls, dados: dict) -> "Atividade":
        return cls(
            id=dados.get("id", ""),
            contrato_id=dados.get("contrato_id", ""),
            descricao=dados.get("descricao", ""),
            quantidade_contratada=dados.get("quantidade_contratada", 0),
            quantidade_entregue=dados.get("quantidade_entregue", 0),
        )
