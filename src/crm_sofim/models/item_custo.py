"""Modelo de domínio de Item de Custo do orçamento no CRM SofiM."""
from __future__ import annotations

from dataclasses import dataclass

from crm_sofim.models._conversoes import para_float, texto_limpo

TIPOS_ITEM = ("servico", "custo_variavel")

_ALIASES_TIPO = {
    "servico": "servico",
    "serviço": "servico",
    "custo_variavel": "custo_variavel",
    "custo variavel": "custo_variavel",
    "custo variável": "custo_variavel",
}


@dataclass
class ItemCusto:
    """Representa uma linha de serviço ou custo variável dentro de um orçamento."""

    id: str
    orcamento_id: str
    descricao: str
    categoria: str = "serviço"
    quantidade: float = 1.0
    unidade: str = "serviço"
    valor_unitario: float = 0.0
    tipo_item: str = "servico"

    def __post_init__(self) -> None:
        self.id = texto_limpo(self.id)
        self.orcamento_id = texto_limpo(self.orcamento_id)
        self.descricao = texto_limpo(self.descricao)
        self.categoria = texto_limpo(self.categoria) or "serviço"
        self.quantidade = para_float(self.quantidade)
        self.unidade = texto_limpo(self.unidade) or "serviço"
        self.valor_unitario = para_float(self.valor_unitario)
        tipo_bruto = texto_limpo(self.tipo_item).lower() or "servico"
        self.tipo_item = _ALIASES_TIPO.get(tipo_bruto, tipo_bruto)
        self.validar()

    def validar(self) -> None:
        if not self.id:
            raise ValueError("O código do item é obrigatório.")
        if not self.orcamento_id:
            raise ValueError("O código do orçamento do item é obrigatório.")
        if not self.descricao:
            raise ValueError("A descrição do item é obrigatória.")
        if self.quantidade < 0:
            raise ValueError("A quantidade não pode ser negativa.")
        if self.valor_unitario < 0:
            raise ValueError("O valor unitário não pode ser negativo.")
        if self.tipo_item not in TIPOS_ITEM:
            raise ValueError(
                f"Tipo de item inválido ({self.tipo_item!r}). Use 'servico' ou 'custo_variavel'."
            )

    @property
    def eh_custo_variavel(self) -> bool:
        return self.tipo_item == "custo_variavel"

    @property
    def subtotal(self) -> float:
        return round(self.quantidade * self.valor_unitario, 2)

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "orcamento_id": self.orcamento_id,
            "descricao": self.descricao,
            "categoria": self.categoria,
            "quantidade": self.quantidade,
            "unidade": self.unidade,
            "valor_unitario": round(self.valor_unitario, 2),
            "tipo_item": self.tipo_item,
        }

    @classmethod
    def from_dict(cls, dados: dict) -> "ItemCusto":
        return cls(
            id=dados.get("id", ""),
            orcamento_id=dados.get("orcamento_id", ""),
            descricao=dados.get("descricao", ""),
            categoria=dados.get("categoria", "serviço"),
            quantidade=dados.get("quantidade", 1.0),
            unidade=dados.get("unidade", "serviço"),
            valor_unitario=dados.get("valor_unitario", 0.0),
            tipo_item=dados.get("tipo_item", "servico"),
        )
