'''Modelo para orçamentos'''
from dataclasses import dataclass
from datetime import date

from crm_sofim.utils.serializers import data_para_iso, para_data
from crm_sofim.utils.validators import validar_status

STATUS_ORCAMENTO = {"rascunho", "aprovado", "recusado"}


@dataclass
class Orcamento:
    '''Orçamento de um cliente: custo de produção mais margem de lucro'''

    id: str
    cliente_id: str
    descricao: str
    margem_percentual: float
    data_criacao: date | None = None
    status: str = "rascunho"

    def __post_init__(self) -> None:
        """Valida e padroniza os dados do orçamento após a criação."""
        if not self.cliente_id.strip():
            raise ValueError("O ID do cliente é obrigatório.")
        if not self.descricao.strip():
            raise ValueError("A descrição é obrigatória.")
        if self.margem_percentual < 0:
            raise ValueError("A margem não pode ser negativa.")
        if not validar_status(self.status, STATUS_ORCAMENTO):
            raise ValueError(f"Status inválido. Escolha entre: {', '.join(STATUS_ORCAMENTO)}.")
        self.descricao = self.descricao.strip()
        self.status = self.status.strip().lower()
        if self.data_criacao is None:
            self.data_criacao = date.today()

    def preco_final(self, custo_total: float) -> float:
        """Custo total mais a margem de lucro em cima."""
        return custo_total * (1 + self.margem_percentual / 100)

    def to_dict(self) -> dict:
        """Converte o orçamento para um dicionário pronto para o Google Sheets."""
        return {
            "id": self.id,
            "cliente_id": self.cliente_id,
            "descricao": self.descricao,
            "margem_percentual": self.margem_percentual,
            "data_criacao": data_para_iso(self.data_criacao),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Orcamento":
        """Reconstrói um orçamento a partir de uma linha da planilha."""
        return cls(
            id=str(data["id"]),
            cliente_id=str(data["cliente_id"]),
            descricao=str(data["descricao"]),
            margem_percentual=float(data["margem_percentual"]),
            data_criacao=para_data(data["data_criacao"]),
            status=str(data["status"]),
        )
