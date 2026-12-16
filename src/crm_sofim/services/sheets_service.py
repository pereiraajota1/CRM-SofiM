"""Acesso ao Google Sheets: ler, inserir, atualizar e excluir linhas."""
from pathlib import Path
import streamlit as st
import gspread

RAIZ = Path(__file__).resolve().parents[3]
CHAVE = RAIZ / "credenciais" / "chave.json"
NOME_PLANILHA = "CRM Sofim"
SEGUNDOS_CACHE = 30


@st.cache_resource
def _abrir_planilha(nome_planilha: str):
    """Conecta com a conta de serviço via st.secrets (nuvem) ou chave.json (local)."""
    if "gcp_service_account" in st.secrets:
        cliente = gspread.service_account_from_dict(dict(st.secrets["gcp_service_account"]))
    else:
        cliente = gspread.service_account(filename=str(CHAVE))
    return cliente.open(nome_planilha)


@st.cache_data(ttl=SEGUNDOS_CACHE, show_spinner=False)
def _ler_aba(nome_planilha: str, aba: str) -> list[dict]:
    """Lê a aba inteira e guarda o resultado por 30 segundos."""
    planilha = _abrir_planilha(nome_planilha)
    return planilha.worksheet(aba).get_all_records()


def limpar_cache() -> None:
    """Descarta as leituras guardadas, para a próxima já vir atualizada."""
    _ler_aba.clear()


class SheetsService:
    """Conversa com a planilha, usando uma aba por tabela."""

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
        cabecalho = ws.row_values(1)
        linha = [dados.get(coluna, "") for coluna in cabecalho]
        ws.append_row(linha, value_input_option="RAW")
        limpar_cache()

    def inserir_varios(self, aba: str, lista_dados: list[dict]) -> None:
        """Adiciona várias linhas de uma vez, com uma única escrita."""
        if not lista_dados:
            return
        ws = self.planilha.worksheet(aba)
        cabecalho = ws.row_values(1)
        linhas = [
            [dados.get(coluna, "") for coluna in cabecalho]
            for dados in lista_dados
        ]
        ws.append_rows(linhas, value_input_option="RAW")
        limpar_cache()

    def atualizar(self, aba: str, id_registro: str, dados: dict) -> None:
        """Atualiza somente os campos enviados, preservando os demais."""
        ws = self.planilha.worksheet(aba)
        # Leitura direta, sem cache, para nunca errar o número da linha.
        registros = ws.get_all_records()
        cabecalho = ws.row_values(1)

        for numero_linha, registro in enumerate(registros, start=2):
            if str(registro.get("id")) == str(id_registro):
                registro_atualizado = dict(registro)
                registro_atualizado.update(dados)

                linha = [
                    registro_atualizado.get(coluna, "")
                    for coluna in cabecalho
                ]

                ws.update(
                    values=[linha],
                    range_name=f"A{numero_linha}",
                    raw=True,
                )
                limpar_cache()
                return

        raise ValueError(
            f"Registro {id_registro} não encontrado em {aba}."
        )

    def excluir(self, aba: str, id_registro: str) -> None:
        """Apaga a linha que tem esse id."""
        ws = self.planilha.worksheet(aba)
        celula = ws.find(str(id_registro), in_column=1)
        if celula is None:
            raise ValueError(f"Registro {id_registro} não encontrado em {aba}.")
        ws.delete_rows(celula.row)
        limpar_cache()
