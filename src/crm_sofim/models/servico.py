"""Modelo de domínio de Serviço e Pacote do catálogo SofiM."""
from __future__ import annotations

from dataclasses import dataclass, replace

from crm_sofim.models._conversoes import para_bool, para_float, texto_limpo
from crm_sofim.models.precificacao import ConfigPrecificacao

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
    tipo: str = "servico"
    custo_direto: float = 0.0
    horas_estimadas: float = 0.0
    preco_praticado: float = 0.0

    def __post_init__(self) -> None:
        self.id = texto_limpo(self.id)
        self.nome = texto_limpo(self.nome)
        self.descricao = texto_limpo(self.descricao)
        self.unidade = texto_limpo(self.unidade).lower() or "serviço"
        if self.unidade == "servico":
            self.unidade = "serviço"
        self.composicao_interna = texto_limpo(self.composicao_interna)
        self.ativo = para_bool(self.ativo, padrao=True)
        self.tipo = texto_limpo(self.tipo).lower() or "servico"
        if self.tipo == "serviço":
            self.tipo = "servico"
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
            raise ValueError(
                f"Unidade inválida ({self.unidade!r}). Use: {', '.join(UNIDADES_SERVICO)}."
            )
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
        return replace(self, ativo=False)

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
            id=dados.get("id", ""),
            nome=dados.get("nome", ""),
            descricao=dados.get("descricao", ""),
            unidade=dados.get("unidade", "serviço"),
            custo_base=dados.get("custo_base", 0.0),
            composicao_interna=dados.get("composicao_interna", ""),
            ativo=dados.get("ativo", True),
            tipo=dados.get("tipo", "servico"),
            custo_direto=dados.get("custo_direto", 0.0),
            horas_estimadas=dados.get("horas_estimadas", 0.0),
            preco_praticado=dados.get("preco_praticado", 0.0),
        )
