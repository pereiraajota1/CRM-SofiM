"""Modelo para orçamentos."""
from dataclasses import dataclass
from datetime import date

from crm_sofim.utils.serializers import data_para_iso, para_bool, para_data
from crm_sofim.utils.validators import validar_status

STATUS_ORCAMENTO = {"rascunho", "enviado", "aprovado", "recusado"}


@dataclass
class Orcamento:
    """Orçamento de um cliente: custos fixos + custos variáveis + margem final."""

    id: str
    cliente_id: str
    descricao: str
    margem_percentual: float
    data_criacao: date | None = None
    status: str = "rascunho"
    ativo: bool = True
    limite_revisoes: int = 3
    valor_revisao_extra: float = 0.0
    local_servico: str = ""

    def __post_init__(self) -> None:
        if not self.cliente_id.strip():
            raise ValueError("O ID do cliente é obrigatório.")

        if not self.descricao.strip():
            raise ValueError("A descrição é obrigatória.")

        if self.margem_percentual < 0:
            raise ValueError("A margem não pode ser negativa.")

        if self.limite_revisoes < 0:
            raise ValueError("O limite de revisões não pode ser negativo.")

        if self.valor_revisao_extra < 0:
            raise ValueError("O valor por revisão extra não pode ser negativo.")

        self.status = self.status.strip().lower()

        if not validar_status(self.status, STATUS_ORCAMENTO):
            raise ValueError(
                f"Status inválido. Escolha entre: {', '.join(sorted(STATUS_ORCAMENTO))}."
            )

        self.descricao = self.descricao.strip()
        self.local_servico = self.local_servico.strip()

        if self.data_criacao is None:
            self.data_criacao = date.today()

    def preco_final(self, custo_total: float) -> float:
        """Calcula o custo total (fixo + variável) acrescido da margem."""
        return custo_total * (1 + self.margem_percentual / 100)

    def to_dict(self) -> dict:
        """Converte o orçamento para o formato do Google Sheets."""
        return {
            "id": self.id,
            "cliente_id": self.cliente_id,
            "descricao": self.descricao,
            "margem_percentual": self.margem_percentual,
            "data_criacao": data_para_iso(self.data_criacao),
            "status": self.status,
            "ativo": self.ativo,
            "limite_revisoes": self.limite_revisoes,
            "valor_revisao_extra": self.valor_revisao_extra,
            "local_servico": self.local_servico,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Orcamento":
        """Reconstrói um orçamento a partir de uma linha da planilha."""
        return cls(
            id=str(data["id"]),
            cliente_id=str(data["cliente_id"]),
            descricao=str(data["descricao"]),
            margem_percentual=float(data.get("margem_percentual") or 0),
            data_criacao=para_data(data["data_criacao"]),
            status=str(data.get("status") or "rascunho"),
            ativo=para_bool(data.get("ativo", True)),
            limite_revisoes=int(float(data.get("limite_revisoes") or 3)),
            valor_revisao_extra=float(data.get("valor_revisao_extra") or 0),
            local_servico=str(data.get("local_servico") or ""),
        )
