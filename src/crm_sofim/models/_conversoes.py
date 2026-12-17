"""Conversões e limpezas compartilhadas pelos models do CRM SofiM."""
from __future__ import annotations

import math
from datetime import date, datetime


def texto_limpo(valor: object) -> str:
    """Converte valor em string limpa, removendo NaN/Inf e '.0' de inteiros."""
    if valor is None:
        return ""
    if isinstance(valor, bool):
        return str(valor)
    if isinstance(valor, float):
        if not math.isfinite(valor):
            return ""
        if valor.is_integer():
            return str(int(valor))
    texto = str(valor).strip()
    return "" if texto.lower() in {"nan", "inf", "-inf"} else texto


def para_float(valor: object, padrao: float = 0.0) -> float:
    """Converte número ou texto monetário/percentual (BR/US) em float finito."""
    if isinstance(valor, bool) or valor is None:
        return padrao
    if isinstance(valor, (int, float)):
        numero = float(valor)
        return numero if math.isfinite(numero) else padrao

    texto = (
        str(valor)
        .strip()
        .replace("R$", "")
        .replace("%", "")
        .replace(" ", "")
        .replace("\u00a0", "")
    )
    if not texto:
        return padrao

    if "," in texto and "." in texto:
        if texto.rfind(",") > texto.rfind("."):
            texto = texto.replace(".", "").replace(",", ".")
        else:
            texto = texto.replace(",", "")
    elif "," in texto:
        texto = (
            texto.replace(",", ".")
            if texto.count(",") == 1
            else texto.replace(",", "")
        )
    elif texto.count(".") > 1:
        texto = texto.replace(".", "")

    try:
        numero = float(texto)
    except ValueError:
        return padrao
    return numero if math.isfinite(numero) else padrao


def para_int(valor: object, padrao: int = 0) -> int:
    """Converte valor inteiro/decimal/texto (ex.: '2.0') em int, ignorando bool."""
    if isinstance(valor, bool) or valor is None:
        return padrao
    if isinstance(valor, int):
        return valor
    if isinstance(valor, float):
        return int(valor) if math.isfinite(valor) else padrao

    limpo = texto_limpo(valor)
    if not limpo:
        return padrao
    numero = para_float(limpo, padrao=float("nan"))
    return padrao if math.isnan(numero) else int(numero)


def para_bool(valor: object, padrao: bool = True) -> bool:
    """Converte representações comuns de tabela/formulário em booleano."""
    if isinstance(valor, bool):
        return valor
    if valor is None:
        return padrao
    if isinstance(valor, (int, float)):
        if not math.isfinite(float(valor)):
            return padrao
        return float(valor) != 0.0

    texto = str(valor).strip().lower()
    if not texto or texto == "nan":
        return padrao
    if texto in {"false", "f", "0", "0.0", "0,0", "não", "nao", "n", "no"}:
        return False
    if texto in {"true", "t", "1", "1.0", "1,0", "sim", "s", "yes", "y"}:
        return True
    return padrao


def para_data_opcional(valor: object) -> date | None:
    """Converte date, datetime ou string ISO/BR para date; retorna None se vazio/inválido."""
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor

    texto = texto_limpo(valor)
    if not texto:
        return None

    trecho = texto[:10]
    if len(trecho) == 10 and trecho[4] == "-" and trecho[7] == "-":
        try:
            return date.fromisoformat(trecho)
        except ValueError:
            return None
    if len(trecho) == 10 and trecho[2] == "/" and trecho[5] == "/":
        try:
            return datetime.strptime(trecho, "%d/%m/%Y").date()
        except ValueError:
            return None
    return None


def para_data(valor: object, padrao: date | None = None) -> date:
    """Converte valor em date obrigatório; lança ValueError se inválido e sem padrão."""
    convertida = para_data_opcional(valor)
    if convertida is not None:
        return convertida
    if padrao is not None:
        return padrao
    raise ValueError(f"Data inválida ou ausente: {valor!r}.")


def data_iso(valor: object, padrao: str = "") -> str:
    """Normaliza data para string ISO (AAAA-MM-DD)."""
    convertida = para_data_opcional(valor)
    return convertida.isoformat() if convertida is not None else padrao


def data_para_iso(valor: date | None) -> str:
    """Serializa date ou None para string ISO (AAAA-MM-DD ou vazio)."""
    return valor.isoformat() if isinstance(valor, date) else ""
