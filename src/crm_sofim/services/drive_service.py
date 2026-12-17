"""Integração com o Google Drive via Google Apps Script."""
import base64
import json
import urllib.error
import urllib.request

import streamlit as st


def enviar_pacote_contrato(
    nome_pasta: str,
    arquivos: list[dict],
) -> dict:
    """
    Cria uma pasta no Google Drive e envia a lista de arquivos.

    Cada item de `arquivos` deve conter:
    - nome: str (ex.: 'ORC-104_Orcamento.pdf')
    - mime_type: str (ex.: 'application/pdf')
    - conteudo: bytes
    """
    if "google_drive" not in st.secrets:
        raise RuntimeError(
            "Configuração [google_drive] não encontrada em st.secrets."
        )

    config = st.secrets["google_drive"]
    webhook_url = str(config["webhook_url"]).strip()
    token = str(config["token"]).strip()
    pasta_raiz = str(config.get("pasta_raiz", "CRM SofiM - Contratos")).strip()

    arquivos_codificados = [
        {
            "nome": item["nome"],
            "mime_type": item["mime_type"],
            "base64": base64.b64encode(item["conteudo"]).decode("ascii"),
        }
        for item in arquivos
    ]

    payload = json.dumps(
        {
            "token": token,
            "pasta_raiz": pasta_raiz,
            "nome_pasta": nome_pasta,
            "arquivos": arquivos_codificados,
        }
    ).encode("utf-8")

    requisicao = urllib.request.Request(
        webhook_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(requisicao, timeout=45) as resposta:
            corpo = resposta.read().decode("utf-8")
    except urllib.error.URLError as erro:
        raise RuntimeError(f"Falha ao conectar com o Google Drive: {erro}") from erro

    try:
        resultado = json.loads(corpo)
    except json.JSONDecodeError as erro:
        raise RuntimeError(
            "Resposta inesperada do Google Apps Script. Verifique se o App da Web "
            "foi publicado com acesso para 'Qualquer pessoa'."
        ) from erro

    if not resultado.get("ok"):
        raise RuntimeError(
            f"Erro ao salvar no Google Drive: {resultado.get('erro', 'desconhecido')}"
        )

    return resultado
