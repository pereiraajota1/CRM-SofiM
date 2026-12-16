"""Modelo para o catálogo de serviços com custos fixos embutidos."""
from dataclasses import dataclass

from crm_sofim.utils.serializers import para_bool


@dataclass
class Servico:
    """Representa um serviço padrão da SofiM com seu custo fixo de execução."""

    id: str
    nome: str
    descricao: str
    unidade: str
    custo_base: float
    composicao_interna: str = ""
    ativo: bool = True

    def __post_init__(self) -> None:
        if not self.nome.strip():
            raise ValueError("O nome do serviço é obrigatório.")
        if not self.unidade.strip():
            raise ValueError("A unidade do serviço é obrigatória.")
        if self.custo_base < 0:
            raise ValueError("O custo base não pode ser negativo.")

        self.nome = self.nome.strip()
        self.descricao = self.descricao.strip()
        self.unidade = self.unidade.strip().lower()
        self.composicao_interna = self.composicao_interna.strip()

    def to_dict(self) -> dict:
        """Converte o serviço para o formato da aba 'servicos' do Google Sheets."""
        return {
            "id": self.id,
            "nome": self.nome,
            "descricao": self.descricao,
            "unidade": self.unidade,
            "custo_base": self.custo_base,
            "composicao_interna": self.composicao_interna,
            "ativo": self.ativo,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Servico":
        """Reconstrói um serviço a partir de uma linha da planilha."""
        return cls(
            id=str(data["id"]),
            nome=str(data["nome"]),
            descricao=str(data.get("descricao") or ""),
            unidade=str(data.get("unidade") or "serviço"),
            custo_base=float(data.get("custo_base") or 0),
            composicao_interna=str(data.get("composicao_interna") or ""),
            ativo=para_bool(data.get("ativo", True)),
        )
