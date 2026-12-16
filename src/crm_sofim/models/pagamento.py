"""Modelo para controle financeiro de parcelas e pagamentos."""
from dataclasses import dataclass
from datetime import date


from crm_sofim.utils.serializers import (
    data_para_iso,
    para_bool,
    para_data,
    para_data_opcional,
)
from crm_sofim.utils.validators import validar_status, validar_valor_positivo


STATUS_PAGAMENTO = {"pendente", "pago", "atrasado", "cancelado"}


@dataclass
class Pagamento:  # pylint: disable=too-many-instance-attributes
    """Representa uma parcela ou mensalidade vinculada a um contrato."""

    id: str
    contrato_id: str
    cliente_id: str
    parcela_numero: int
    valor: float
    data_vencimento: date
    data_pagamento: date | None = None
    status: str = "pendente"
    nf_emitida: bool = False
    numero_nf: str = ""
    link_nf: str = ""

    def __post_init__(self) -> None:
        """Valida e normaliza os dados financeiros da parcela."""
        if not self.contrato_id.strip():
            raise ValueError("O ID do contrato é obrigatório.")

        if not self.cliente_id.strip():
            raise ValueError("O ID do cliente é obrigatório.")

        if self.parcela_numero < 1:
            raise ValueError("O número da parcela deve ser maior ou igual a 1.")

        if not validar_valor_positivo(self.valor):
            raise ValueError("O valor da parcela deve ser maior que zero.")

        if not validar_status(self.status, STATUS_PAGAMENTO):
            raise ValueError(f"Status inválido. Escolha entre: {', '.join(STATUS_PAGAMENTO)}.")

        self.status = self.status.strip().lower()

        # Garante coerência entre status 'pago' e a data de pagamento
        if self.status == "pago" and self.data_pagamento is None:
            self.data_pagamento = date.today()

    @property
    def esta_atrasado(self) -> bool:
        """Retorna True se a parcela não foi paga e o vencimento já passou."""
        return self.status in {"pendente", "atrasado"} and self.data_vencimento < date.today()

    @property
    def precisa_emitir_nf(self) -> bool:
        """Retorna True se o pagamento já foi compensado mas a NF ainda não foi enviada."""
        return self.status == "pago" and not self.nf_emitida

    def to_dict(self) -> dict:
        """Converte o objeto Pagamento para um dicionário pronto para o Google Sheets."""
        return {
            "id": self.id,
            "contrato_id": self.contrato_id,
            "cliente_id": self.cliente_id,
            "parcela_numero": self.parcela_numero,
            "valor": self.valor,
            "data_vencimento": data_para_iso(self.data_vencimento),
            "data_pagamento": data_para_iso(self.data_pagamento),
            "status": self.status,
            "nf_emitida": self.nf_emitida,
            "numero_nf": self.numero_nf,
            "link_nf": self.link_nf,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Pagamento":
        """Reconstrói um objeto Pagamento a partir de uma linha da planilha."""
        return cls(
            id=str(data["id"]),
            contrato_id=str(data["contrato_id"]),
            cliente_id=str(data["cliente_id"]),
            parcela_numero=int(data["parcela_numero"]),
            valor=float(data["valor"]),
            data_vencimento=para_data(data["data_vencimento"]),
            data_pagamento=para_data_opcional(data.get("data_pagamento")),
            status=str(data["status"]),
            nf_emitida=para_bool(data["nf_emitida"]),
            numero_nf=str(data.get("numero_nf", "")),
            link_nf=str(data.get("link_nf", "")),
        )
