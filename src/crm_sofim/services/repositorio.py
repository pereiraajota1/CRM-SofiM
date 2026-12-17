"""Contrato único de repositório e fábrica para trocar o banco em um só lugar."""
from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class RepositorioBase(Protocol):
    """Interface padrão de acesso a dados usada por serviços e páginas."""

    def listar(self, aba: str) -> list[dict]:
        """Devolve todas as linhas da tabela/aba."""
        ...

    def inserir(self, aba: str, dados: dict) -> None:
        """Insere um novo registro na tabela/aba."""
        ...

    def inserir_varios(self, aba: str, lista_dados: list[dict]) -> None:
        """Insere vários registros em lote na tabela/aba."""
        ...

    def atualizar(self, aba: str, id_registro: str, dados: dict) -> None:
        """Atualiza apenas os campos informados do registro com esse id."""
        ...

    def excluir(self, aba: str, id_registro: str) -> None:
        """Remove o registro com esse id."""
        ...

    def garantir_tabela(self, nome: str, cabecalho: list[str]) -> None:
        """Garante que a tabela/aba exista com todas as colunas informadas."""
        ...

    def obter_mapa_numerico(
        self, tabela: str, coluna_id: str, coluna_valor: str
    ) -> dict[str, float]:
        """Devolve um mapa id -> valor float preservando decimais."""
        ...


def obter_repositorio() -> RepositorioBase:
    """Fábrica única do banco ativo; para trocar de banco, altere só esta função."""
    from crm_sofim.services.sheets_service import SheetsService

    return SheetsService()
