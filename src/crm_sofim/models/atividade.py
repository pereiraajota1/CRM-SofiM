'''Modelo para atividades de um contrato'''
from dataclasses import dataclass


@dataclass
class Atividade:
    '''Serviço incluído em um contrato, com o controle do que já foi entregue'''

    id: str
    contrato_id: str
    descricao: str
    quantidade_contratada: int
    quantidade_entregue: int = 0

    def __post_init__(self) -> None:
        """Valida os dados da atividade após a criação."""
        if not self.contrato_id.strip():
            raise ValueError("O ID do contrato é obrigatório.")

        if not self.descricao.strip():
            raise ValueError("A descrição da atividade é obrigatória.")

        if self.quantidade_contratada < 1:
            raise ValueError("A quantidade contratada deve ser pelo menos 1.")

        if self.quantidade_entregue < 0:
            raise ValueError("A quantidade entregue não pode ser negativa.")

        if self.quantidade_entregue > self.quantidade_contratada:
            raise ValueError("A quantidade entregue não pode passar da contratada.")

        self.descricao = self.descricao.strip()

    @property
    def quantidade_pendente(self) -> int:
        """Quanto ainda falta entregar."""
        return self.quantidade_contratada - self.quantidade_entregue

    @property
    def concluida(self) -> bool:
        """True quando tudo que foi contratado já foi entregue."""
        return self.quantidade_pendente == 0

    def to_dict(self) -> dict:
        """Converte a atividade para um dicionário pronto para o Google Sheets."""
        return {
            "id": self.id,
            "contrato_id": self.contrato_id,
            "descricao": self.descricao,
            "quantidade_contratada": self.quantidade_contratada,
            "quantidade_entregue": self.quantidade_entregue,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Atividade":
        """Reconstrói uma atividade a partir de uma linha da planilha."""
        return cls(
            id=str(data["id"]),
            contrato_id=str(data["contrato_id"]),
            descricao=str(data["descricao"]),
            quantidade_contratada=int(data["quantidade_contratada"]),
            quantidade_entregue=int(data["quantidade_entregue"] or 0),
        )
