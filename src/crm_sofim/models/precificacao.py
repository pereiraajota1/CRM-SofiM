"""Modelo de domínio de precificação baseado no método Sebrae (Custeio por Absorção, Mark-up Divisor, DRE Unitária e PE)."""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date


def para_float(valor: object, padrao: float = 0.0) -> float:
    """Converte número nativo ou texto monetário/percentual (BR ou US) em float."""
    if isinstance(valor, bool) or valor is None:
        return padrao
    if isinstance(valor, (int, float)):
        return float(valor)

    texto = (
        str(valor)
        .strip()
        .replace("R$", "")
        .replace("%", "")
        .replace(" ", "")
        .replace("\u00a0", "")
    )
    if not texto:
        return padrao

    if "," in texto and "." in texto:
        if texto.rfind(",") > texto.rfind("."):
            texto = texto.replace(".", "").replace(",", ".")
        else:
            texto = texto.replace(",", "")
    elif "," in texto:
        texto = (
            texto.replace(",", ".")
            if texto.count(",") == 1
            else texto.replace(",", "")
        )
    elif texto.count(".") > 1:
        texto = texto.replace(".", "")

    try:
        return float(texto)
    except ValueError:
        return padrao


def para_bool(valor: object, padrao: bool = True) -> bool:
    """Converte representações de planilha em booleano."""
    if isinstance(valor, bool):
        return valor
    if valor is None:
        return padrao
    texto = str(valor).strip().lower()
    if not texto:
        return padrao
    return texto not in ("false", "0", "não", "nao", "n", "no")


@dataclass
class ConfigPrecificacao:
    """Parâmetros globais mensais da empresa para formação de preço (Sebrae)."""

    id: str = "CFG-001"
    faturamento_medio_mensal: float = 0.0
    mod_mensal: float = 0.0
    cif_mensal: float = 0.0
    horas_produtivas_mes: float = 100.0
    despesas_fixas_mensais: float = 0.0
    depreciacao_mensal: float = 0.0
    tributos_percentual: float = 0.0
    comissao_percentual: float = 0.0
    lucro_desejado_percentual: float = 0.0
    atualizado_em: str = ""

    def __post_init__(self) -> None:
        self.id = str(self.id or "CFG-001").strip()
        self.faturamento_medio_mensal = para_float(self.faturamento_medio_mensal)
        self.mod_mensal = para_float(self.mod_mensal)
        self.cif_mensal = para_float(self.cif_mensal)
        self.horas_produtivas_mes = para_float(self.horas_produtivas_mes)
        self.despesas_fixas_mensais = para_float(self.despesas_fixas_mensais)
        self.depreciacao_mensal = para_float(self.depreciacao_mensal)
        self.tributos_percentual = para_float(self.tributos_percentual)
        self.comissao_percentual = para_float(self.comissao_percentual)
        self.lucro_desejado_percentual = para_float(self.lucro_desejado_percentual)
        self.atualizado_em = str(self.atualizado_em or date.today().isoformat()).strip()
        self.validar()

    def validar(self) -> None:
        campos_nao_negativos = (
            ("Faturamento médio mensal", self.faturamento_medio_mensal),
            ("Mão de obra direta mensal (MOD)", self.mod_mensal),
            ("Custos indiretos mensais (CIF)", self.cif_mensal),
            ("Horas produtivas por mês", self.horas_produtivas_mes),
            ("Despesas fixas mensais", self.despesas_fixas_mensais),
            ("Depreciação mensal", self.depreciacao_mensal),
            ("Tributos (%)", self.tributos_percentual),
            ("Comissão (%)", self.comissao_percentual),
            ("Lucro desejado (%)", self.lucro_desejado_percentual),
        )
        for rotulo, valor in campos_nao_negativos:
            if valor < 0:
                raise ValueError(f"{rotulo} não pode ser negativo.")

        if (self.mod_mensal > 0 or self.cif_mensal > 0) and self.horas_produtivas_mes <= 0:
            raise ValueError(
                "Informe horas produtivas por mês maior que zero para ratear MOD e CIF."
            )

        if self.depreciacao_mensal > (self.despesas_fixas_mensais + self.cif_mensal):
            raise ValueError(
                "A depreciação mensal não pode ser maior que despesas fixas + CIF."
            )

        if self.soma_percentuais_receita >= 100.0:
            raise ValueError(
                "A soma de % despesas + % tributos + % comissão + % lucro atingiu "
                f"{self.soma_percentuais_receita:.2f}%. Ela precisa ser menor que 100%."
            )

    @property
    def taxa_mod_hora(self) -> float:
        if self.horas_produtivas_mes <= 0:
            return 0.0
        return self.mod_mensal / self.horas_produtivas_mes

    @property
    def taxa_cif_hora(self) -> float:
        if self.horas_produtivas_mes <= 0:
            return 0.0
        return self.cif_mensal / self.horas_produtivas_mes

    @property
    def custo_hora_producao(self) -> float:
        return self.taxa_mod_hora + self.taxa_cif_hora

    @property
    def percentual_despesas(self) -> float:
        if self.faturamento_medio_mensal <= 0:
            return 0.0
        return (self.despesas_fixas_mensais / self.faturamento_medio_mensal) * 100.0

    @property
    def soma_percentuais_receita(self) -> float:
        return (
            self.percentual_despesas
            + self.tributos_percentual
            + self.comissao_percentual
            + self.lucro_desejado_percentual
        )

    @property
    def markup_divisor(self) -> float:
        divisor = 1.0 - (self.soma_percentuais_receita / 100.0)
        return (1.0 / divisor) if divisor > 0 else 0.0

    def calcular_preco_alvo(self, custo_unitario: float) -> float:
        """Aplica o mark-up divisor do Sebrae sobre o custo unitário (CSP)."""
        if custo_unitario <= 0 or self.markup_divisor <= 0:
            return 0.0
        return round(custo_unitario * self.markup_divisor, 2)

    def dre_unitaria(self, preco_venda: float, custo_unitario: float) -> dict[str, float]:
        """Monta a DRE gerencial unitária (prova real do preço)."""
        tributos = preco_venda * (self.tributos_percentual / 100.0)
        comissoes = preco_venda * (self.comissao_percentual / 100.0)
        despesas = preco_venda * (self.percentual_despesas / 100.0)
        margem_contribuicao = preco_venda - custo_unitario - tributos - comissoes
        lucro = margem_contribuicao - despesas
        margem_lucro_pct = (lucro / preco_venda * 100.0) if preco_venda > 0 else 0.0
        return {
            "preco_venda": round(preco_venda, 2),
            "custo_unitario": round(custo_unitario, 2),
            "tributos": round(tributos, 2),
            "comissoes": round(comissoes, 2),
            "despesas": round(despesas, 2),
            "margem_contribuicao": round(margem_contribuicao, 2),
            "lucro": round(lucro, 2),
            "margem_lucro_pct": round(margem_lucro_pct, 2),
        }

    def ponto_equilibrio(
        self,
        ticket_medio: float,
        custo_variavel_unitario: float = 0.0,
        incluir_mod_cif_nos_fixos: bool = True,
    ) -> dict[str, float | int | bool]:
        """Calcula Ponto de Equilíbrio Contábil e Financeiro (Sebrae, seção 2)."""
        gastos_fixos = self.despesas_fixas_mensais + (
            self.mod_mensal + self.cif_mensal if incluir_mod_cif_nos_fixos else 0.0
        )
        pct_variavel = (self.tributos_percentual + self.comissao_percentual) / 100.0
        mcu = ticket_medio - (custo_variavel_unitario + ticket_medio * pct_variavel)

        if ticket_medio <= 0 or mcu <= 0:
            return {
                "viavel": False,
                "gastos_fixos_contabil": round(gastos_fixos, 2),
                "gastos_fixos_financeiro": round(max(0.0, gastos_fixos - self.depreciacao_mensal), 2),
                "mcu": round(mcu, 2),
                "pe_contabil": 0,
                "pe_contabil_exato": 0.0,
                "pe_financeiro": 0,
                "pe_financeiro_exato": 0.0,
                "fat_pe_contabil": 0.0,
                "fat_pe_financeiro": 0.0,
            }

        gf_financeiro = max(0.0, gastos_fixos - self.depreciacao_mensal)
        pe_cont_exato = gastos_fixos / mcu
        pe_fin_exato = gf_financeiro / mcu
        return {
            "viavel": True,
            "gastos_fixos_contabil": round(gastos_fixos, 2),
            "gastos_fixos_financeiro": round(gf_financeiro, 2),
            "mcu": round(mcu, 2),
            "pe_contabil": math.ceil(pe_cont_exato),
            "pe_contabil_exato": round(pe_cont_exato, 2),
            "pe_financeiro": math.ceil(pe_fin_exato),
            "pe_financeiro_exato": round(pe_fin_exato, 2),
            "fat_pe_contabil": round(pe_cont_exato * ticket_medio, 2),
            "fat_pe_financeiro": round(pe_fin_exato * ticket_medio, 2),
        }

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "faturamento_medio_mensal": round(self.faturamento_medio_mensal, 2),
            "mod_mensal": round(self.mod_mensal, 2),
            "cif_mensal": round(self.cif_mensal, 2),
            "horas_produtivas_mes": round(self.horas_produtivas_mes, 2),
            "despesas_fixas_mensais": round(self.despesas_fixas_mensais, 2),
            "depreciacao_mensal": round(self.depreciacao_mensal, 2),
            "tributos_percentual": round(self.tributos_percentual, 2),
            "comissao_percentual": round(self.comissao_percentual, 2),
            "lucro_desejado_percentual": round(self.lucro_desejado_percentual, 2),
            "atualizado_em": self.atualizado_em,
        }

    @classmethod
    def from_dict(cls, dados: dict) -> "ConfigPrecificacao":
        return cls(
            id=str(dados.get("id") or "CFG-001"),
            faturamento_medio_mensal=para_float(dados.get("faturamento_medio_mensal")),
            mod_mensal=para_float(dados.get("mod_mensal")),
            cif_mensal=para_float(dados.get("cif_mensal")),
            horas_produtivas_mes=para_float(dados.get("horas_produtivas_mes"), padrao=100.0),
            despesas_fixas_mensais=para_float(dados.get("despesas_fixas_mensais")),
            depreciacao_mensal=para_float(dados.get("depreciacao_mensal")),
            tributos_percentual=para_float(dados.get("tributos_percentual")),
            comissao_percentual=para_float(dados.get("comissao_percentual")),
            lucro_desejado_percentual=para_float(dados.get("lucro_desejado_percentual")),
            atualizado_em=str(dados.get("atualizado_em") or "").strip(),
        )
