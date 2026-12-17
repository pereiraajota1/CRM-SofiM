"""Modelo de domínio de Serviço e Pacote do catálogo SofiM."""
from __future__ import annotations

from dataclasses import dataclass

from crm_sofim.models.precificacao import ConfigPrecificacao, para_bool, para_float

UNIDADES_SERVICO = ("serviço", "hora", "dia", "unidade", "km")
TIPOS_SERVICO = ("servico", "pacote")


@dataclass
class Servico:
    """Representa um serviço base ou pacote comercial no catálogo."""

    id: str
    nome: str
    descricao: str = ""
    unidade: str = "serviço"
    custo_base: float = 0.0
    composicao_interna: str = ""
    ativo: bool = True
    # Campos opcionais (Sebrae) — compatíveis com linhas antigas de 7 colunas
    tipo: str = "servico"
    custo_direto: float = 0.0
    horas_estimadas: float = 0.0
    preco_praticado: float = 0.0

    def __post_init__(self) -> None:
        self.id = str(self.id or "").strip()
        self.nome = str(self.nome or "").strip()
        self.descricao = str(self.descricao or "").strip()
        self.unidade = str(self.unidade or "serviço").strip().lower()
        self.composicao_interna = str(self.composicao_interna or "").strip()
        self.ativo = para_bool(self.ativo, padrao=True)
        self.tipo = str(self.tipo or "servico").strip().lower()
        self.custo_base = para_float(self.custo_base)
        self.custo_direto = para_float(self.custo_direto)
        self.horas_estimadas = para_float(self.horas_estimadas)
        self.preco_praticado = para_float(self.preco_praticado)
        self.validar()

    def validar(self) -> None:
        if not self.id:
            raise ValueError("O código do serviço é obrigatório.")
        if not self.nome:
            raise ValueError("Informe o nome do serviço.")
        if self.unidade not in UNIDADES_SERVICO:
            self.unidade = "serviço"
        if self.tipo not in TIPOS_SERVICO:
            raise ValueError("Tipo inválido. Use 'servico' ou 'pacote'.")
        if self.custo_base < 0:
            raise ValueError("O custo fixo base não pode ser negativo.")
        if self.custo_direto < 0:
            raise ValueError("O custo direto não pode ser negativo.")
        if self.horas_estimadas < 0:
            raise ValueError("As horas estimadas não podem ser negativas.")
        if self.preco_praticado < 0:
            raise ValueError("O preço praticado não pode ser negativo.")

    def custo_unitario(self, config: ConfigPrecificacao | None = None) -> float:
        """Calcula o CSP (custo direto + MOD + CIF) ou usa custo_base manual."""
        if (
            self.horas_estimadas > 0
            and config is not None
            and config.custo_hora_producao > 0
        ):
            return round(
                self.custo_direto + self.horas_estimadas * config.custo_hora_producao,
                2,
            )
        return round(self.custo_base, 2)

    def origem_custo(self, config: ConfigPrecificacao | None = None) -> str:
        """Indica se o CSP exibido veio do rateio Sebrae ou do custo manual."""
        if (
            self.horas_estimadas > 0
            and config is not None
            and config.custo_hora_producao > 0
        ):
            return f"{self.horas_estimadas:g} h × rateio + direto"
        return "Custo manual"

    def desativado(self) -> "Servico":
        """Retorna cópia do serviço marcada como inativa (exclusão lógica)."""
        return Servico(
            id=self.id,
            nome=self.nome,
            descricao=self.descricao,
            unidade=self.unidade,
            custo_base=self.custo_base,
            composicao_interna=self.composicao_interna,
            ativo=False,
            tipo=self.tipo,
            custo_direto=self.custo_direto,
            horas_estimadas=self.horas_estimadas,
            preco_praticado=self.preco_praticado,
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "nome": self.nome,
            "descricao": self.descricao,
            "unidade": self.unidade,
            "custo_base": round(self.custo_base, 2),
            "composicao_interna": self.composicao_interna,
            "ativo": self.ativo,
            "tipo": self.tipo,
            "custo_direto": round(self.custo_direto, 2),
            "horas_estimadas": round(self.horas_estimadas, 2),
            "preco_praticado": round(self.preco_praticado, 2),
        }

    @classmethod
    def from_dict(cls, dados: dict) -> "Servico":
        return cls(
            id=str(dados.get("id") or ""),
            nome=str(dados.get("nome") or ""),
            descricao=str(dados.get("descricao") or ""),
            unidade=str(dados.get("unidade") or "serviço"),
            custo_base=para_float(dados.get("custo_base")),
            composicao_interna=str(dados.get("composicao_interna") or ""),
            ativo=para_bool(dados.get("ativo"), padrao=True),
            tipo=str(dados.get("tipo") or "servico"),
            custo_direto=para_float(dados.get("custo_direto")),
            horas_estimadas=para_float(dados.get("horas_estimadas")),
            preco_praticado=para_float(dados.get("preco_praticado")),
        )
