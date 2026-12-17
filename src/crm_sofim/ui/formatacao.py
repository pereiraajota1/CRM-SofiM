"""Funções puras de formatação, sanitização e geração de códigos para a interface."""
from __future__ import annotations

import html
import math
import re
from collections.abc import Iterable
from datetime import date, datetime

from crm_sofim.models._conversoes import para_float
from crm_sofim.utils.validators import limpar_documento, limpar_numeros

_REGEX_ARQUIVO_INVALIDO = re.compile(r'[\\/*?:"<>|\x00-\x1f]+')
_REGEX_ESPACOS = re.compile(r"\s+")


def texto_puro(valor: object) -> str:
    """Converte valor em texto limpo, evitando 'None', 'NaN' e '.0' em floats inteiros."""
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
    return "" if texto.lower() == "nan" else texto


def texto_seguro(valor: object, vazio: str = "—") -> str:
    """Escapa texto para HTML seguro e devolve 'vazio' quando não houver conteúdo."""
    texto = texto_puro(valor)
    return html.escape(texto, quote=True) if texto else vazio


def iniciais_do_nome(nome: object) -> str:
    """Devolve até duas iniciais em maiúsculo a partir do nome."""
    partes = texto_puro(nome).split()[:2]
    if not partes:
        return "?"
    return "".join(parte[0] for parte in partes).upper()


def formatar_moeda(valor: object) -> str:
    """Formata número ou texto monetário no padrão brasileiro (ex.: R$ 6.100,00)."""
    numero = para_float(valor)
    if not math.isfinite(numero) or abs(numero) < 0.005:
        numero = 0.0
    sinal = "-" if numero < 0 else ""
    texto = f"{abs(numero):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{sinal}R$ {texto}"


def data_opcional_iso(valor: object) -> str:
    """Converte date, datetime, data ISO ou DD/MM/AAAA para 'AAAA-MM-DD' (ou '')."""
    if isinstance(valor, datetime):
        return valor.date().isoformat()
    if isinstance(valor, date):
        return valor.isoformat()
    texto = texto_puro(valor)
    if not texto:
        return ""
    try:
        return date.fromisoformat(texto[:10]).isoformat()
    except ValueError:
        pass
    try:
        return datetime.strptime(texto[:10], "%d/%m/%Y").date().isoformat()
    except ValueError:
        return ""


def formatar_data(valor: object) -> str:
    """Formata data como DD/MM/AAAA; devolve '—' quando vazia ou texto escapado."""
    iso = data_opcional_iso(valor)
    if iso:
        return date.fromisoformat(iso).strftime("%d/%m/%Y")
    return texto_seguro(valor)


def formatar_data_hora(valor: object) -> str:
    """Formata data e hora como DD/MM/AAAA HH:MM:SS."""
    if isinstance(valor, datetime):
        return valor.strftime("%d/%m/%Y %H:%M:%S")
    texto = texto_puro(valor)
    if not texto:
        return "—"
    candidato = texto[:19].replace("T", " ")
    try:
        return datetime.strptime(candidato, "%Y-%m-%d %H:%M:%S").strftime(
            "%d/%m/%Y %H:%M:%S"
        )
    except ValueError:
        return formatar_data(texto)


def esta_ativo(registro: dict) -> bool:
    """Indica se um registro está ativo; vazio ou ausente conta como ativo."""
    valor = registro.get("ativo", True)
    if isinstance(valor, bool):
        return valor
    texto = texto_puro(valor).lower()
    if not texto:
        return True
    return texto not in ("false", "0", "não", "nao", "n", "no")


def digitos_com_zero(valor: object, tamanho: int) -> str:
    """Mantém apenas dígitos ASCII e recoloca zeros à esquerda perdidos na planilha."""
    digitos = limpar_numeros(valor)
    return digitos.zfill(tamanho) if digitos else ""


def documento_para_edicao(valor: object) -> str:
    """Normaliza CPF (11 dígitos) ou CNPJ numérico/alfanumérico (14) para edição."""
    doc = limpar_documento(valor)
    if not doc:
        return ""
    tem_letras = any("A" <= char <= "Z" for char in doc)
    if not tem_letras:
        if len(doc) <= 11:
            return doc.zfill(11)
        if len(doc) <= 14:
            return doc.zfill(14)
    return doc


def formatar_documento(valor: object) -> str:
    """Formata CPF (11 dígitos) ou CNPJ numérico/alfanumérico (14 caracteres)."""
    doc = limpar_documento(valor)
    if not doc:
        return "—"
    tem_letras = any("A" <= char <= "Z" for char in doc)
    if not tem_letras and len(doc) <= 11:
        d = doc.zfill(11)
        return f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}"
    if len(doc) == 14 or (not tem_letras and len(doc) <= 14):
        d = doc.zfill(14)
        return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"
    return texto_seguro(valor)


def formatar_cep(valor: object) -> str:
    """Formata CEP como 00000-000, recolocando zeros à esquerda quando necessário."""
    digitos = limpar_numeros(valor)
    if not digitos:
        return "—"
    if len(digitos) <= 8:
        d = digitos.zfill(8)
        return f"{d[:5]}-{d[5:]}"
    return texto_seguro(valor)


def formatar_telefone(valor: object) -> str:
    """Formata telefone ou WhatsApp (ex.: (73) 98812-3456), removendo DDI 55."""
    digitos = limpar_numeros(valor)
    if len(digitos) > 11 and digitos.startswith("55"):
        digitos = digitos[2:]
    if len(digitos) == 11:
        return f"({digitos[:2]}) {digitos[2:7]}-{digitos[7:]}"
    if len(digitos) == 10:
        return f"({digitos[:2]}) {digitos[2:6]}-{digitos[6:]}"
    if len(digitos) == 9:
        return f"{digitos[:5]}-{digitos[5:]}"
    if len(digitos) == 8:
        return f"{digitos[:4]}-{digitos[4:]}"
    return texto_seguro(valor)


def proximos_codigos(
    registros: Iterable[object],
    prefixo: str,
    quantidade: int = 1,
    campo_id: str = "id",
) -> list[str]:
    """Gera códigos sequenciais (ex.: CLI-002), ignorando IDs vazios ou fora do padrão."""
    if quantidade < 1:
        return []
    prefixo_limpo = prefixo.strip().upper()
    numeros: list[int] = []
    for registro in registros:
        bruto = (
            registro.get(campo_id, "")
            if isinstance(registro, dict)
            else getattr(registro, campo_id, "")
        )
        partes = texto_puro(bruto).split("-")
        if (
            len(partes) == 2
            and partes[0].upper() == prefixo_limpo
            and partes[1].isascii()
            and partes[1].isdigit()
        ):
            numeros.append(int(partes[1]))
    inicio = max(numeros, default=0) + 1
    return [f"{prefixo_limpo}-{n:03d}" for n in range(inicio, inicio + quantidade)]


def proximo_codigo(
    registros: Iterable[object],
    prefixo: str,
    campo_id: str = "id",
) -> str:
    """Devolve apenas o próximo código sequencial (atalho de proximos_codigos)."""
    return proximos_codigos(registros, prefixo, quantidade=1, campo_id=campo_id)[0]


def nome_arquivo_limpo(texto: object, padrao: str = "Documento") -> str:
    """Remove caracteres inválidos e evita caminhos relativos em nomes para o Drive."""
    limpo = _REGEX_ARQUIVO_INVALIDO.sub("", texto_puro(texto))
    limpo = _REGEX_ESPACOS.sub(" ", limpo).strip().strip(".")
    limpo = limpo.replace("..", "")
    return limpo.strip() or padrao
