"""Modelo de domínio de Orçamento do CRM SofiM."""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date

from crm_sofim.models.precificacao import para_bool, para_float


def _texto_limpo(valor: object) -> str:
    if valor is None:
        return ""
    if isinstance(valor, float) and math.isnan(valor):
        return ""
    texto = str(valor).strip()
    return "" if texto.lower() == "nan" else texto


def _data_iso(valor: object) -> str:
    if isinstance(valor, date):
        return valor.isoformat()[:10]
    return _texto_limpo(valor)[:10]


def _float_seguro(valor: object) -> float:
    numero = para_float(valor)
    return numero if math.isfinite(numero) else 0.0


@dataclass
class Orcamento:
    """Representa uma proposta comercial (orçamento)."""

    id: str
    cliente_id: str
    descricao: str
    margem_percentual: float = 0.0
    data_criacao: str = ""
    status: str = "Rascunho"
    ativo: bool = True
    limite_revisoes: int = 3
    valor_revisao_extra: float = 0.0
    local_servico: str = ""

    def __post_init__(self) -> None:
        self.id = _texto_limpo(self.id)
        self.cliente_id = _texto_limpo(self.cliente_id)
        self.descricao = _texto_limpo(self.descricao)
        self.margem_percentual = _float_seguro(self.margem_percentual)
        self.data_criacao = _data_iso(self.data_criacao) or date.today().isoformat()
        self.status = _texto_limpo(self.status) or "Rascunho"
        self.ativo = para_bool(self.ativo, padrao=True)
        if self.limite_revisoes is None or _texto_limpo(self.limite_revisoes) == "":
            self.limite_revisoes = 3
        else:
            limite = _float_seguro(self.limite_revisoes)
            self.limite_revisoes = int(limite)
        self.valor_revisao_extra = _float_seguro(self.valor_revisao_extra)
        self.local_servico = _texto_limpo(self.local_servico)
        self.validar()

    def validar(self) -> None:
        if not self.id:
            raise ValueError("O código do orçamento é obrigatório.")
        if not self.cliente_id:
            raise ValueError("O cliente do orçamento é obrigatório.")
        if not self.descricao:
            raise ValueError("A descrição do orçamento é obrigatória.")
        if self.margem_percentual < 0:
            raise ValueError("A margem percentual não pode ser negativa.")
        if self.limite_revisoes < 0:
            raise ValueError("O limite de revisões não pode ser negativo.")
        if self.valor_revisao_extra < 0:
            raise ValueError("O valor da revisão extra não pode ser negativo.")

    def com_status(self, novo_status: str) -> "Orcamento":
        """Retorna cópia completa do orçamento com novo status."""
        return Orcamento(
            id=self.id,
            cliente_id=self.cliente_id,
            descricao=self.descricao,
            margem_percentual=self.margem_percentual,
            data_criacao=self.data_criacao,
            status=novo_status,
            ativo=self.ativo,
            limite_revisoes=self.limite_revisoes,
            valor_revisao_extra=self.valor_revisao_extra,
            local_servico=self.local_servico,
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "cliente_id": self.cliente_id,
            "descricao": self.descricao,
            "margem_percentual": round(self.margem_percentual, 2),
            "data_criacao": self.data_criacao,
            "status": self.status,
            "ativo": self.ativo,
            "limite_revisoes": self.limite_revisoes,
            "valor_revisao_extra": round(self.valor_revisao_extra, 2),
            "local_servico": self.local_servico,
        }

    @classmethod
    def from_dict(cls, dados: dict) -> "Orcamento":
        limite_bruto = dados.get("limite_revisoes")
        limite_padrao = (
            3
            if limite_bruto is None or _texto_limpo(limite_bruto) == ""
            else limite_bruto
        )
        return cls(
            id=dados.get("id", ""),
            cliente_id=dados.get("cliente_id", ""),
            descricao=dados.get("descricao", ""),
            margem_percentual=dados.get("margem_percentual", 0.0),
            data_criacao=dados.get("data_criacao", ""),
            status=dados.get("status", "Rascunho"),
            ativo=dados.get("ativo", True),
            limite_revisoes=limite_padrao,
            valor_revisao_extra=dados.get("valor_revisao_extra", 0.0),
            local_servico=dados.get("local_servico", ""),
        )
