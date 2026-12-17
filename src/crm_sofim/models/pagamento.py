"""Modelo de domínio para controle financeiro de parcelas e pagamentos."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from crm_sofim.models._conversoes import (
    data_para_iso,
    para_bool,
    para_data,
    para_data_opcional,
    para_float,
    para_int,
    texto_limpo,
)

STATUS_PAGAMENTO = frozenset({"pendente", "pago", "atrasado", "cancelado"})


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
        self.id = texto_limpo(self.id)
        self.contrato_id = texto_limpo(self.contrato_id)
        self.cliente_id = texto_limpo(self.cliente_id)
        self.parcela_numero = para_int(self.parcela_numero, padrao=0)
        self.valor = para_float(self.valor)
        self.data_vencimento = para_data(self.data_vencimento)
        self.data_pagamento = para_data_opcional(self.data_pagamento)
        self.status = texto_limpo(self.status).lower() or "pendente"
        self.nf_emitida = para_bool(self.nf_emitida, padrao=False)
        self.numero_nf = texto_limpo(self.numero_nf)
        self.link_nf = texto_limpo(self.link_nf)
        self.validar()

        if self.status == "pago" and self.data_pagamento is None:
            self.data_pagamento = date.today()

    def validar(self) -> None:
        if not self.id:
            raise ValueError("O código do pagamento é obrigatório.")
        if not self.contrato_id:
            raise ValueError("O ID do contrato é obrigatório.")
        if not self.cliente_id:
            raise ValueError("O ID do cliente é obrigatório.")
        if self.parcela_numero < 1:
            raise ValueError("O número da parcela deve ser maior ou igual a 1.")
        if self.valor <= 0:
            raise ValueError("O valor da parcela deve ser maior que zero.")
        if self.status not in STATUS_PAGAMENTO:
            opcoes = ", ".join(sorted(STATUS_PAGAMENTO))
            raise ValueError(f"Status inválido ({self.status!r}). Escolha entre: {opcoes}.")

    @property
    def esta_atrasado(self) -> bool:
        """True se a parcela não foi paga e o vencimento já passou."""
        return self.status in {"pendente", "atrasado"} and self.data_vencimento < date.today()

    @property
    def precisa_emitir_nf(self) -> bool:
        """True se o pagamento já foi compensado mas a NF ainda não foi enviada."""
        return self.status == "pago" and not self.nf_emitida

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "contrato_id": self.contrato_id,
            "cliente_id": self.cliente_id,
            "parcela_numero": self.parcela_numero,
            "valor": round(self.valor, 2),
            "data_vencimento": data_para_iso(self.data_vencimento),
            "data_pagamento": data_para_iso(self.data_pagamento),
            "status": self.status,
            "nf_emitida": self.nf_emitida,
            "numero_nf": self.numero_nf,
            "link_nf": self.link_nf,
        }

    @classmethod
    def from_dict(cls, dados: dict) -> "Pagamento":
        return cls(
            id=dados.get("id", ""),
            contrato_id=dados.get("contrato_id", ""),
            cliente_id=dados.get("cliente_id", ""),
            parcela_numero=dados.get("parcela_numero", 0),
            valor=dados.get("valor", 0.0),
            data_vencimento=dados.get("data_vencimento", ""),
            data_pagamento=dados.get("data_pagamento"),
            status=dados.get("status", "pendente"),
            nf_emitida=dados.get("nf_emitida", False),
            numero_nf=dados.get("numero_nf", ""),
            link_nf=dados.get("link_nf", ""),
        )
