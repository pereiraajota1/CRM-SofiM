'''Acesso ao Google Sheets: ler, inserir, atualizar e excluir linhas'''
from pathlib import Path

import gspread

RAIZ = Path(__file__).resolve().parents[3]
CHAVE = RAIZ / "credenciais" / "chave.json"
NOME_PLANILHA = "CRM Sofim"


class SheetsService:
    '''Conversa com a planilha, usando uma aba por tabela'''

    def __init__(self, nome_planilha: str = NOME_PLANILHA) -> None:
        """Conecta com a conta de serviço e abre a planilha."""
        cliente = gspread.service_account(filename=str(CHAVE))
        self.planilha = cliente.open(nome_planilha)

    def listar(self, aba: str) -> list[dict]:
        """Devolve todas as linhas da aba como lista de dicionários."""
        return self.planilha.worksheet(aba).get_all_records()

    def inserir(self, aba: str, dados: dict) -> None:
        """Adiciona uma linha no fim da aba, seguindo a ordem do cabeçalho."""
        ws = self.planilha.worksheet(aba)
        cabecalho = ws.row_values(1)
        linha = [dados.get(coluna, "") for coluna in cabecalho]
        ws.append_row(linha, value_input_option="RAW")

    def atualizar(self, aba: str, id_registro: str, dados: dict) -> None:
        """Troca a linha que tem esse id pelos novos dados."""
        ws = self.planilha.worksheet(aba)
        celula = ws.find(str(id_registro), in_column=1)
        if celula is None:
            raise ValueError(f"Registro {id_registro} não encontrado em {aba}.")
        cabecalho = ws.row_values(1)
        linha = [dados.get(coluna, "") for coluna in cabecalho]
        ws.update(values=[linha], range_name=f"A{celula.row}", raw=True)

    def excluir(self, aba: str, id_registro: str) -> None:
        """Apaga a linha que tem esse id."""
        ws = self.planilha.worksheet(aba)
        celula = ws.find(str(id_registro), in_column=1)
        if celula is None:
            raise ValueError(f"Registro {id_registro} não encontrado em {aba}.")
        ws.delete_rows(celula.row)
