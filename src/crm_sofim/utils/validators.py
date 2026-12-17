"""Funções utilitárias de limpeza e validação de dados."""
from __future__ import annotations

import math
import re
from collections.abc import Iterable

from crm_sofim.models._conversoes import para_float

_REGEX_LOCAL = re.compile(r"^[a-z0-9.!#$%&'*+/=?^_`{|}~-]+\Z")
_REGEX_DOMINIO = re.compile(
    r"^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?"
    r"(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)*"
    r"\.[a-z]{2,}\Z"
)
_REGEX_INSTAGRAM_DOMINIO = re.compile(
    r"^(?:https?://)?(?:www\.)?instagram\.com/", re.IGNORECASE
)
_PESOS_CNPJ_DV1 = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
_PESOS_CNPJ_DV2 = (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)


def limpar_numeros(texto: object) -> str:
    """Mantém apenas dígitos ASCII, evitando '.0' em floats inteiros e erros com None."""
    if texto is None or isinstance(texto, bool):
        return ""
    if isinstance(texto, float):
        if not math.isfinite(texto):
            return ""
        if texto.is_integer():
            texto = int(texto)
    return "".join(char for char in str(texto) if "0" <= char <= "9")


def limpar_documento(documento: object) -> str:
    """Remove pontuação preservando dígitos e letras A-Z (suporte a CNPJ alfanumérico)."""
    if documento is None or isinstance(documento, bool):
        return ""
    if isinstance(documento, float):
        if not math.isfinite(documento):
            return ""
        if documento.is_integer():
            documento = int(documento)
    texto = str(documento).strip().upper()
    if texto == "NAN":
        return ""
    return "".join(
        char for char in texto if ("0" <= char <= "9") or ("A" <= char <= "Z")
    )


def _cpf_valido(doc: str) -> bool:
    """Valida CPF pelos dígitos verificadores (módulo 11)."""
    if len(doc) != 11 or not all("0" <= c <= "9" for c in doc) or len(set(doc)) == 1:
        return False
    for pos in (9, 10):
        soma = sum(int(doc[i]) * (pos + 1 - i) for i in range(pos))
        dv = (soma * 10) % 11
        if dv == 10:
            dv = 0
        if dv != int(doc[pos]):
            return False
    return True


def _cnpj_valido(doc: str) -> bool:
    """Valida CNPJ numérico ou alfanumérico pelo módulo 11 (IN RFB nº 2.229/2024)."""
    if len(doc) != 14 or not all("0" <= c <= "9" for c in doc[12:]):
        return False
    if not all(("0" <= c <= "9") or ("A" <= c <= "Z") for c in doc[:12]):
        return False
    if len(set(doc)) == 1:
        return False

    valores = [ord(c) - 48 for c in doc[:12]]
    resto1 = sum(v * p for v, p in zip(valores, _PESOS_CNPJ_DV1)) % 11
    dv1 = 0 if resto1 < 2 else 11 - resto1
    if dv1 != int(doc[12]):
        return False

    valores.append(dv1)
    resto2 = sum(v * p for v, p in zip(valores, _PESOS_CNPJ_DV2)) % 11
    dv2 = 0 if resto2 < 2 else 11 - resto2
    return dv2 == int(doc[13])


def validar_documento(documento: object) -> bool:
    """Valida CPF (11 dígitos) ou CNPJ numérico/alfanumérico (14 caracteres)."""
    doc_limpo = limpar_documento(documento)
    if len(doc_limpo) == 11:
        return _cpf_valido(doc_limpo)
    if len(doc_limpo) == 14:
        return _cnpj_valido(doc_limpo)
    return False


def validar_email(email: object) -> bool:
    """Faz validação estrutural básica de formato de e-mail."""
    if email is None or isinstance(email, bool):
        return False
    texto = str(email).strip().lower()
    if not texto or len(texto) > 254 or texto.count("@") != 1:
        return False
    local, dominio = texto.split("@", 1)
    if not local or ".." in local or local.startswith(".") or local.endswith("."):
        return False
    return bool(_REGEX_LOCAL.fullmatch(local) and _REGEX_DOMINIO.fullmatch(dominio))


def formatar_instagram(arroba: object) -> str:
    """Limpa espaços, URLs do Instagram e '@' duplicados; retorna '' se vazio."""
    if arroba is None or isinstance(arroba, bool):
        return ""
    texto = str(arroba).strip()
    if not texto or texto.lower() in {"nan", "none"}:
        return ""
    if _REGEX_INSTAGRAM_DOMINIO.match(texto):
        caminho = _REGEX_INSTAGRAM_DOMINIO.sub("", texto, count=1)
        texto = caminho.split("?", 1)[0].split("#", 1)[0].strip("/")
        texto = texto.split("/", 1)[0]
    texto = texto.replace(" ", "").lstrip("@").strip("/")
    if not texto:
        return ""
    return f"@{texto.lower()}"


def validar_valor_positivo(valor: object) -> bool:
    """Verifica se um valor financeiro (número ou texto BR/US) é finito e maior que zero."""
    if valor is None or isinstance(valor, bool):
        return False
    numero = para_float(valor, padrao=0.0)
    return math.isfinite(numero) and numero > 0


def validar_dia_mes(dia: object) -> bool:
    """Verifica se o valor representa um dia inteiro válido (1 a 31)."""
    if dia is None or isinstance(dia, bool):
        return False
    if isinstance(dia, int):
        numero = dia
    elif isinstance(dia, float):
        if not math.isfinite(dia) or not dia.is_integer():
            return False
        numero = int(dia)
    else:
        texto = str(dia).strip()
        if not texto.isascii() or not texto.isdigit():
            return False
        numero = int(texto)
    return 1 <= numero <= 31


def validar_status(status: object, permitidos: Iterable[str]) -> bool:
    """Verifica se o status pertence ao conjunto permitido (ignora maiúsculas e espaços)."""
    if status is None or isinstance(status, bool):
        return False
    alvo = str(status).strip().lower()
    if not alvo:
        return False
    opcoes = {str(item).strip().lower() for item in permitidos if item is not None}
    return alvo in opcoes
