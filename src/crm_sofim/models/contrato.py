'''Modelo para contratos de prestação de serviços'''
from dataclasses import dataclass
from datetime import date

from crm_sofim.utils.serializers import data_para_iso, para_bool, para_data
from crm_sofim.utils.validators import validar_status, validar_valor_positivo

STATUS_CONTRATO = {"ativo", "encerrado", "cancelado"}
TIPOS_CONTRATO = {"pontual", "plano"}


@dataclass
class Contrato:  # pylint: disable=too-many-instance-attributes
    '''Classe que cria o contrato'''

    id: str
    cliente_id: str
    tipo: str
    valor_total: float
    local_servico: str
    data_inicio: date
    data_fim: date
    desconto: float = 0.0
    limite_revisoes: int = 3
    renovacao_automatica: bool = False
    status: str = "ativo"

    def __post_init__(self) -> None:
        """Valida as regras de negócio do contrato após a criação."""
        if not self.cliente_id.strip():
            raise ValueError("O ID do cliente é obrigatório.")

        if not validar_status(self.tipo, TIPOS_CONTRATO):
            raise ValueError(f"Tipo inválido. Escolha entre: {', '.join(TIPOS_CONTRATO)}.")

        if not validar_valor_positivo(self.valor_total):
            raise ValueError("O valor total deve ser maior que zero.")

        if self.desconto < 0 or self.desconto >= self.valor_total:
            raise ValueError("O desconto deve ser zero ou maior, e menor que o valor total.")

        if self.limite_revisoes < 0:
            raise ValueError("O limite de revisões não pode ser negativo.")

        if self.data_fim < self.data_inicio:
            raise ValueError("A data de término não pode ser anterior à de início.")

        if not validar_status(self.status, STATUS_CONTRATO):
            raise ValueError(f"Status inválido. Escolha entre: {', '.join(STATUS_CONTRATO)}.")

        self.tipo = self.tipo.strip().lower()
        self.status = self.status.strip().lower()
        self.local_servico = self.local_servico.strip()

    @property
    def valor_final(self) -> float:
        """Valor a ser cobrado, já com o desconto aplicado."""
        return self.valor_total - self.desconto

    @property
    def dias_para_vencer(self) -> int:
        """Dias que faltam para o fim do contrato (negativo se já venceu)."""
        return (self.data_fim - date.today()).days

    @property
    def esta_vencendo(self) -> bool:
        """True se o contrato estiver ativo e vencer nos próximos 30 dias."""
        return self.status == "ativo" and 0 <= self.dias_para_vencer <= 30

    def to_dict(self) -> dict:
        """Converte o contrato para um dicionário pronto para o Google Sheets."""
        return {
            "id": self.id,
            "cliente_id": self.cliente_id,
            "tipo": self.tipo,
            "valor_total": self.valor_total,
            "desconto": self.desconto,
            "local_servico": self.local_servico,
            "limite_revisoes": self.limite_revisoes,
            "data_inicio": data_para_iso(self.data_inicio),
            "data_fim": data_para_iso(self.data_fim),
            "renovacao_automatica": self.renovacao_automatica,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Contrato":
        """Reconstrói um contrato a partir de uma linha da planilha."""
        return cls(
            id=str(data["id"]),
            cliente_id=str(data["cliente_id"]),
            tipo=str(data["tipo"]),
            valor_total=float(data["valor_total"]),
            desconto=float(data["desconto"] or 0),
            local_servico=str(data["local_servico"]),
            limite_revisoes=int(data["limite_revisoes"]),
            data_inicio=para_data(data["data_inicio"]),
            data_fim=para_data(data["data_fim"]),
            renovacao_automatica=para_bool(data["renovacao_automatica"]),
            status=str(data["status"]),
        )
