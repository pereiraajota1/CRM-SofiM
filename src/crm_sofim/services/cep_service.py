"""Consulta de endereço pelo CEP usando a API gratuita ViaCEP."""
import json
import urllib.error
import urllib.request

URL_VIACEP = "https://viacep.com.br/ws/{cep}/json/"
TEMPO_LIMITE = 5


def so_digitos(valor: str) -> str:
    """Devolve apenas os dígitos de um texto."""
    return "".join(c for c in str(valor) if c.isdigit())


def buscar_endereco(cep: str) -> dict | None:
    """Busca rua e cidade pelo CEP; devolve None se for inválido ou não existir."""
    digitos = so_digitos(cep)
    if len(digitos) != 8:
        return None
    try:
        with urllib.request.urlopen(
            URL_VIACEP.format(cep=digitos), timeout=TEMPO_LIMITE
        ) as resposta:
            dados = json.loads(resposta.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError):
        return None
    if dados.get("erro"):
        return None
    return {
        "rua": dados.get("logradouro", ""),
        "bairro": dados.get("bairro", ""),
        "cidade": dados.get("localidade", ""),
        "uf": dados.get("uf", ""),
    }
