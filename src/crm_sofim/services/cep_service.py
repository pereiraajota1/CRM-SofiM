"""Consulta de endereço pelo CEP usando a API gratuita ViaCEP."""
from __future__ import annotations

import json
import urllib.error
import urllib.request

from crm_sofim.utils.validators import limpar_numeros

URL_VIACEP = "https://viacep.com.br/ws/{cep}/json/"
TEMPO_LIMITE = 5


def so_digitos(valor: object) -> str:
    """Devolve apenas os dígitos de um valor (delega para utils.validators)."""
    return limpar_numeros(valor)


def buscar_endereco(cep: object) -> dict[str, str] | None:
    """Busca rua e cidade pelo CEP; devolve None se for inválido ou não existir."""
    digitos = so_digitos(cep)
    if len(digitos) != 8:
        return None

    requisicao = urllib.request.Request(
        URL_VIACEP.format(cep=digitos),
        headers={"User-Agent": "CRM-SofiM/1.0"},
    )
    try:
        with urllib.request.urlopen(requisicao, timeout=TEMPO_LIMITE) as resposta:
            dados = json.loads(resposta.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError):
        return None

    if not isinstance(dados, dict):
        return None
    erro = dados.get("erro")
    if erro is True or str(erro).strip().lower() == "true":
        return None

    return {
        "rua": str(dados.get("logradouro") or "").strip(),
        "bairro": str(dados.get("bairro") or "").strip(),
        "cidade": str(dados.get("localidade") or "").strip(),
        "uf": str(dados.get("uf") or "").strip(),
    }
