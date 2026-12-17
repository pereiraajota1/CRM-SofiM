"""Camada de compatibilidade que delega conversões para models._conversoes."""
from __future__ import annotations

from crm_sofim.models._conversoes import (
    data_para_iso,
    para_bool as _para_bool,
    para_data,
    para_data_opcional,
)


def para_bool(valor: object, padrao: bool = False) -> bool:
    """Converte valores de planilha para booleano (padrão False por compatibilidade)."""
    return _para_bool(valor, padrao=padrao)


__all__ = [
    "data_para_iso",
    "para_bool",
    "para_data",
    "para_data_opcional",
]
