"""Acesso ao Google Sheets: ler, inserir, atualizar e excluir linhas."""
from __future__ import annotations

import math
from datetime import date, datetime
from pathlib import Path

import gspread
import streamlit as st

RAIZ = Path(__file__).resolve().parents[3]
CHAVE = RAIZ / "credenciais" / "chave.json"
NOME_PLANILHA = "CRM Sofim"
SEGUNDOS_CACHE = 30


def _ler_credencial_gcp() -> dict | None:
    """Lê st.secrets['gcp_service_account'] sem quebrar se não houver secrets.toml."""
    try:
        if "gcp_service_account" in st.secrets:
            return dict(st.secrets["gcp_service_account"])
    except Exception:
        return None
    return None


def _sanitizar_celula(valor: object) -> object:
    """Converte tipos não serializáveis (None, date, NaN/Inf) para escrita segura."""
    if valor is None:
        return ""
    if isinstance(valor, datetime):
        return valor.isoformat(sep=" ", timespec="seconds")
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, bool):
        return valor
    if isinstance(valor, float) and not math.isfinite(valor):
        return ""
    if isinstance(valor, (int, float, str)):
        return valor
    return str(valor)


def _normalizar_cabecalho(cabecalho: list) -> list[str]:
    """Remove espaços nas pontas dos nomes de colunas."""
    return [str(coluna).strip() for coluna in cabecalho]


@st.cache_resource
def _abrir_planilha(nome_planilha: str):
    """Conecta com a conta de serviço via st.secrets (nuvem) ou chave.json (local)."""
    credencial = _ler_credencial_gcp()
    if credencial is not None:
        cliente = gspread.service_account_from_dict(credencial)
    else:
        if not CHAVE.exists():
            raise FileNotFoundError(
                f"Credencial do Google Sheets não encontrada em {CHAVE} nem em st.secrets."
            )
        cliente = gspread.service_account(filename=str(CHAVE))
    return cliente.open(nome_planilha)


@st.cache_data(ttl=SEGUNDOS_CACHE, show_spinner=False)
def _ler_aba(nome_planilha: str, aba: str) -> list[dict]:
    """Lê a aba inteira e guarda o resultado por 30 segundos."""
    planilha = _abrir_planilha(nome_planilha)
    registros = planilha.worksheet(aba).get_all_records()
    return [
        {str(chave).strip(): valor for chave, valor in registro.items()}
        for registro in registros
    ]


def limpar_cache() -> None:
    """Descarta as leituras guardadas, para a próxima já vir atualizada."""
    _ler_aba.clear()


class SheetsService:
    """Implementação do repositório usando Google Sheets (uma aba por tabela)."""

    def __init__(self, nome_planilha: str = NOME_PLANILHA) -> None:
        """Guarda o nome da planilha e abre a conexão."""
        self.nome_planilha = nome_planilha
        self.planilha = _abrir_planilha(nome_planilha)

    def listar(self, aba: str) -> list[dict]:
        """Devolve as linhas da aba, vindas do cache de 30 segundos."""
        return _ler_aba(self.nome_planilha, aba)

    def inserir(self, aba: str, dados: dict) -> None:
        """Adiciona uma linha no fim da aba, seguindo a ordem do cabeçalho."""
        ws = self.planilha.worksheet(aba)
        cabecalho = _normalizar_cabecalho(ws.row_values(1))
        if not any(cabecalho):
            raise ValueError(f"A aba '{aba}' não possui cabeçalho na linha 1.")
        linha = [_sanitizar_celula(dados.get(coluna, "")) for coluna in cabecalho]
        ws.append_row(linha, value_input_option="RAW")
        limpar_cache()

    def inserir_varios(self, aba: str, lista_dados: list[dict]) -> None:
        """Adiciona várias linhas de uma vez, com uma única escrita."""
        if not lista_dados:
            return
        ws = self.planilha.worksheet(aba)
        cabecalho = _normalizar_cabecalho(ws.row_values(1))
        if not any(cabecalho):
            raise ValueError(f"A aba '{aba}' não possui cabeçalho na linha 1.")
        linhas = [
            [_sanitizar_celula(dados.get(coluna, "")) for coluna in cabecalho]
            for dados in lista_dados
        ]
        ws.append_rows(linhas, value_input_option="RAW")
        limpar_cache()

    def atualizar(self, aba: str, id_registro: str, dados: dict) -> None:
        """Atualiza somente os campos enviados, preservando os demais."""
        alvo = str(id_registro).strip()
        if not alvo:
            raise ValueError("O ID do registro para atualização é obrigatório.")

        ws = self.planilha.worksheet(aba)
        cabecalho = _normalizar_cabecalho(ws.row_values(1))
        if "id" not in cabecalho:
            raise ValueError(f"A aba '{aba}' não possui coluna 'id'.")

        # Leitura direta, sem cache, para nunca errar o número da linha.
        registros = ws.get_all_records()

        for numero_linha, registro_bruto in enumerate(registros, start=2):
            registro = {
                str(chave).strip(): valor for chave, valor in registro_bruto.items()
            }
            if str(registro.get("id", "")).strip() == alvo:
                registro_atualizado = dict(registro)
                registro_atualizado.update(dados)

                linha = [
                    _sanitizar_celula(registro_atualizado.get(coluna, ""))
                    for coluna in cabecalho
                ]

                ws.update(
                    values=[linha],
                    range_name=f"A{numero_linha}",
                    raw=True,
                )
                limpar_cache()
                return

        raise ValueError(f"Registro {id_registro} não encontrado em {aba}.")

    def excluir(self, aba: str, id_registro: str) -> None:
        """Apaga a linha de dados que tem esse id (nunca apaga o cabeçalho)."""
        alvo = str(id_registro).strip()
        if not alvo:
            raise ValueError("O ID do registro para exclusão é obrigatório.")

        ws = self.planilha.worksheet(aba)
        coluna_ids = ws.col_values(1)

        for numero_linha, valor in enumerate(coluna_ids[1:], start=2):
            if str(valor).strip() == alvo:
                ws.delete_rows(numero_linha)
                limpar_cache()
                return

        raise ValueError(f"Registro {id_registro} não encontrado em {aba}.")

    def garantir_tabela(self, nome: str, cabecalho: list[str]) -> None:
        """Garante que a aba exista e contenha todas as colunas do cabeçalho."""
        cabecalho_limpo = [str(c).strip() for c in cabecalho if str(c).strip()]
        if not cabecalho_limpo:
            raise ValueError(f"Cabeçalho vazio para a tabela '{nome}'.")

        try:
            ws = self.planilha.worksheet(nome)
        except gspread.WorksheetNotFound:
            ws = self.planilha.add_worksheet(
                title=nome, rows=200, cols=len(cabecalho_limpo)
            )
            ws.append_row(cabecalho_limpo, value_input_option="RAW")
            limpar_cache()
            return

        cabecalho_bruto = ws.row_values(1)
        cabecalho_atual = _normalizar_cabecalho(cabecalho_bruto)
        while cabecalho_atual and not cabecalho_atual[-1]:
            cabecalho_atual.pop()

        if not any(cabecalho_atual):
            if len(cabecalho_limpo) > ws.col_count:
                ws.add_cols(len(cabecalho_limpo) - ws.col_count)
            ws.update(values=[cabecalho_limpo], range_name="A1", raw=True)
            limpar_cache()
            return

        faltantes = [c for c in cabecalho_limpo if c not in cabecalho_atual]
        if faltantes or cabecalho_atual != cabecalho_bruto:
            novo_cabecalho = cabecalho_atual + faltantes
            if len(novo_cabecalho) > ws.col_count:
                ws.add_cols(len(novo_cabecalho) - ws.col_count)
            ws.update(values=[novo_cabecalho], range_name="A1", raw=True)
            limpar_cache()

    def obter_mapa_numerico(
        self, tabela: str, coluna_id: str, coluna_valor: str
    ) -> dict[str, float]:
        """Lê uma coluna numérica em UNFORMATTED_VALUE para preservar decimais."""
        from crm_sofim.models._conversoes import para_float

        ws = self.planilha.worksheet(tabela)
        linhas = ws.get_values(value_render_option="UNFORMATTED_VALUE")
        if len(linhas) < 2:
            return {}

        cabecalho = _normalizar_cabecalho(linhas[0])
        if coluna_id not in cabecalho or coluna_valor not in cabecalho:
            return {}

        idx_id = cabecalho.index(coluna_id)
        idx_val = cabecalho.index(coluna_valor)
        valores: dict[str, float] = {}

        for linha in linhas[1:]:
            if len(linha) <= max(idx_id, idx_val):
                continue
            chave = str(linha[idx_id]).strip()
            if not chave:
                continue
            bruto = linha[idx_val]
            if isinstance(bruto, bool):
                numero = 0.0
            elif isinstance(bruto, (int, float)):
                numero = float(bruto) if math.isfinite(float(bruto)) else 0.0
            else:
                numero = para_float(bruto)
            valores[chave] = round(numero, 2)

        return valores
