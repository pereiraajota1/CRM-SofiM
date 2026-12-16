"""Modelo para linhas de serviço e custos variáveis de um orçamento."""
from dataclasses import dataclass

TIPOS_ITEM = {"servico", "custo_variavel"}


@dataclass
class ItemCusto:
    """Uma linha do orçamento: serviço contratado (visível) ou custo variável (interno)."""

    id: str
    orcamento_id: str
    descricao: str
    categoria: str
    quantidade: float
    unidade: str
    valor_unitario: float
    tipo_item: str = "servico"

    def __post_init__(self) -> None:
        if not self.orcamento_id.strip():
            raise ValueError("O ID do orçamento é obrigatório.")
        if not self.descricao.strip():
            raise ValueError("A descrição é obrigatória.")
        if self.quantidade <= 0:
            raise ValueError("A quantidade deve ser maior que zero.")
        if self.valor_unitario < 0:
            raise ValueError("O valor unitário não pode ser negativo.")

        self.descricao = self.descricao.strip()
        self.categoria = self.categoria.strip().lower()
        self.tipo_item = self.tipo_item.strip().lower() or "servico"
        if self.tipo_item not in TIPOS_ITEM:
            self.tipo_item = "servico"

    @property
    def total(self) -> float:
        """Quantidade vezes valor unitário."""
        return self.quantidade * self.valor_unitario

    def to_dict(self) -> dict:
        """Converte o item para um dicionário pronto para o Google Sheets."""
        return {
            "id": self.id,
            "orcamento_id": self.orcamento_id,
            "descricao": self.descricao,
            "categoria": self.categoria,
            "quantidade": self.quantidade,
            "unidade": self.unidade,
            "valor_unitario": self.valor_unitario,
            "tipo_item": self.tipo_item,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ItemCusto":
        """Reconstrói um item a partir de uma linha da planilha."""
        return cls(
            id=str(data["id"]),
            orcamento_id=str(data["orcamento_id"]),
            descricao=str(data["descricao"]),
            categoria=str(data["categoria"]),
            quantidade=float(data["quantidade"]),
            unidade=str(data["unidade"]),
            valor_unitario=float(data["valor_unitario"]),
            tipo_item=str(data.get("tipo_item") or "servico"),
        )
