"""Funções auxiliares para converter tipos Python para o Google Sheets e vice-versa."""

from datetime import date


def para_bool(valor: object) -> bool:
    """Converte valores vindos da planilha ('TRUE', True, 1) para booleano real."""
    if isinstance(valor, bool):
        return valor
    return str(valor).strip().upper() in {"TRUE", "1", "SIM", "YES"}


def para_data(valor: object) -> date:
    """Converte uma data em texto ISO ('YYYY-MM-DD') ou objeto date para date."""
    if isinstance(valor, date):
        return valor
    return date.fromisoformat(str(valor).strip())


def para_data_opcional(valor: object) -> date | None:
    """Converte para date ou retorna None caso a célula esteja vazia."""
    if valor is None or str(valor).strip() == "":
        return None
    return para_data(valor)


def data_para_iso(data: date | None) -> str:
    """Converte um objeto date para texto ISO, ou string vazia se for None."""
    return data.isoformat() if data is not None else ""
