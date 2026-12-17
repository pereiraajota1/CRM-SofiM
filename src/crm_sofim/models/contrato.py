"""Modelo de domínio de Contrato / Fechamento do CRM SofiM."""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date

from crm_sofim.models._conversoes import data_iso, para_bool, para_float, texto_limpo


@dataclass
class Contrato:
    """Representa um pacote de fechamento (contrato + NF + pasta no Drive)."""

    id: str
    orcamento_id: str
    cliente_id: str
    data_contrato: str = ""
    valor_total: float = 0.0
    nome_contrato: str = ""
    nome_nota_fiscal: str = ""
    pasta_drive_url: str = ""
    ativo: bool = True

    def __post_init__(self) -> None:
        self.id = texto_limpo(self.id)
        self.orcamento_id = texto_limpo(self.orcamento_id)
        self.cliente_id = texto_limpo(self.cliente_id)
        self.data_contrato = data_iso(self.data_contrato) or date.today().isoformat()
        self.valor_total = para_float(self.valor_total)
        self.nome_contrato = texto_limpo(self.nome_contrato)
        self.nome_nota_fiscal = texto_limpo(self.nome_nota_fiscal)
        self.pasta_drive_url = texto_limpo(self.pasta_drive_url)
        self.ativo = para_bool(self.ativo, padrao=True)
        self.validar()

    def validar(self) -> None:
        if not self.id:
            raise ValueError("O código do contrato é obrigatório.")
        if not self.orcamento_id:
            raise ValueError("O código do orçamento de referência é obrigatório.")
        if not self.cliente_id:
            raise ValueError("O código do cliente é obrigatório.")
        if self.valor_total < 0:
            raise ValueError("O valor total do contrato não pode ser negativo.")

    def desativado(self) -> "Contrato":
        """Retorna cópia marcada como inativa (exclusão lógica)."""
        return replace(self, ativo=False)

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "orcamento_id": self.orcamento_id,
            "cliente_id": self.cliente_id,
            "data_contrato": self.data_contrato,
            "valor_total": round(self.valor_total, 2),
            "nome_contrato": self.nome_contrato,
            "nome_nota_fiscal": self.nome_nota_fiscal,
            "pasta_drive_url": self.pasta_drive_url,
            "ativo": self.ativo,
        }

    @classmethod
    def from_dict(cls, dados: dict) -> "Contrato":
        return cls(
            id=dados.get("id", ""),
            orcamento_id=dados.get("orcamento_id", ""),
            cliente_id=dados.get("cliente_id", ""),
            data_contrato=dados.get("data_contrato", ""),
            valor_total=dados.get("valor_total", 0.0),
            nome_contrato=dados.get("nome_contrato", ""),
            nome_nota_fiscal=dados.get("nome_nota_fiscal", ""),
            pasta_drive_url=dados.get("pasta_drive_url", ""),
            ativo=dados.get("ativo", True),
        )
