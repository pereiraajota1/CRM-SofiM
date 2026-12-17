"""Integração com o Google Drive via Google Apps Script."""
from __future__ import annotations

import base64
import json
import urllib.error
import urllib.request

import streamlit as st


def _ler_config_drive(
    webhook_url: str | None,
    token: str | None,
    pasta_raiz: str | None,
) -> tuple[str, str, str]:
    """Resolve credenciais pelos argumentos ou por st.secrets['google_drive']."""
    if webhook_url is not None and token is not None:
        url = str(webhook_url).strip()
        tok = str(token).strip()
        raiz = str(pasta_raiz or "CRM SofiM - Contratos").strip()
    else:
        try:
            config = st.secrets["google_drive"]
        except Exception as erro:
            raise RuntimeError(
                "Configuração [google_drive] não encontrada em st.secrets."
            ) from erro

        url = str(
            webhook_url if webhook_url is not None else config.get("webhook_url", "")
        ).strip()
        tok = str(token if token is not None else config.get("token", "")).strip()
        raiz = str(
            pasta_raiz
            if pasta_raiz is not None
            else config.get("pasta_raiz", "CRM SofiM - Contratos")
        ).strip()

    if not url or not url.startswith(("https://", "http://")):
        raise RuntimeError(
            "URL do webhook [google_drive] ausente ou inválida em st.secrets."
        )
    if not tok:
        raise RuntimeError("Token [google_drive] ausente em st.secrets.")
    return url, tok, raiz or "CRM SofiM - Contratos"


def enviar_pacote_contrato(
    nome_pasta: str,
    arquivos: list[dict],
    *,
    webhook_url: str | None = None,
    token: str | None = None,
    pasta_raiz: str | None = None,
) -> dict:
    """
    Cria uma pasta no Google Drive e envia a lista de arquivos.

    Cada item de `arquivos` deve conter:
    - nome: str (ex.: 'ORC-104_Orcamento.pdf')
    - mime_type: str (ex.: 'application/pdf')
    - conteudo: bytes
    """
    nome_pasta_limpo = str(nome_pasta or "").strip()
    if not nome_pasta_limpo:
        raise ValueError("O nome da pasta do contrato é obrigatório.")
    if not arquivos:
        raise ValueError("Envie pelo menos um arquivo para o Google Drive.")

    url, tok, raiz = _ler_config_drive(webhook_url, token, pasta_raiz)

    arquivos_codificados = []
    for item in arquivos:
        conteudo = item.get("conteudo")
        if not isinstance(conteudo, (bytes, bytearray, memoryview)):
            raise ValueError(
                f"Conteúdo inválido para o arquivo '{item.get('nome', '')}'."
            )
        nome_arquivo = str(item.get("nome") or "").strip()
        mime_type = str(item.get("mime_type") or "application/octet-stream").strip()
        if not nome_arquivo:
            raise ValueError("Todo arquivo enviado precisa ter um nome.")
        arquivos_codificados.append(
            {
                "nome": nome_arquivo,
                "mime_type": mime_type,
                "base64": base64.b64encode(bytes(conteudo)).decode("ascii"),
            }
        )

    payload = json.dumps(
        {
            "token": tok,
            "pasta_raiz": raiz,
            "nome_pasta": nome_pasta_limpo,
            "arquivos": arquivos_codificados,
        }
    ).encode("utf-8")

    requisicao = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(requisicao, timeout=45) as resposta:
            corpo = resposta.read().decode("utf-8")
    except urllib.error.HTTPError as erro:
        raise RuntimeError(
            f"Google Apps Script respondeu com erro HTTP {erro.code}."
        ) from erro
    except (urllib.error.URLError, TimeoutError) as erro:
        raise RuntimeError(
            f"Falha ao conectar com o Google Drive: {erro}"
        ) from erro

    try:
        resultado = json.loads(corpo)
    except json.JSONDecodeError as erro:
        raise RuntimeError(
            "Resposta inesperada do Google Apps Script. Verifique se o App da Web "
            "foi publicado com acesso para 'Qualquer pessoa'."
        ) from erro

    if not isinstance(resultado, dict):
        raise RuntimeError(
            "Resposta inválida do Google Apps Script (esperado JSON objeto)."
        )

    if not resultado.get("ok"):
        raise RuntimeError(
            f"Erro ao salvar no Google Drive: {resultado.get('erro', 'desconhecido')}"
        )

    return resultado
