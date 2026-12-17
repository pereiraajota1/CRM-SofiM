"""Modelo de domínio de precificação (método Sebrae: absorção, mark-up divisor, DRE unitária e PE)."""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date

from crm_sofim.models._conversoes import data_iso, para_bool, para_float, texto_limpo

__all__ = ["ConfigPrecificacao", "para_bool", "para_float"]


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
        self.id = texto_limpo(self.id) or "CFG-001"
        self.faturamento_medio_mensal = para_float(self.faturamento_medio_mensal)
        self.mod_mensal = para_float(self.mod_mensal)
        self.cif_mensal = para_float(self.cif_mensal)
        self.horas_produtivas_mes = para_float(self.horas_produtivas_mes)
        self.despesas_fixas_mensais = para_float(self.despesas_fixas_mensais)
        self.depreciacao_mensal = para_float(self.depreciacao_mensal)
        self.tributos_percentual = para_float(self.tributos_percentual)
        self.comissao_percentual = para_float(self.comissao_percentual)
        self.lucro_desejado_percentual = para_float(self.lucro_desejado_percentual)
        self.atualizado_em = data_iso(self.atualizado_em) or date.today().isoformat()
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
            if not math.isfinite(valor):
                raise ValueError(f"{rotulo} deve ser um número válido.")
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
        custo = para_float(custo_unitario)
        if custo <= 0 or self.markup_divisor <= 0:
            return 0.0
        return round(custo * self.markup_divisor, 2)

    def dre_unitaria(self, preco_venda: float, custo_unitario: float) -> dict[str, float]:
        """Monta a DRE gerencial unitária (prova real do preço)."""
        preco = para_float(preco_venda)
        custo = para_float(custo_unitario)
        tributos = preco * (self.tributos_percentual / 100.0)
        comissoes = preco * (self.comissao_percentual / 100.0)
        despesas = preco * (self.percentual_despesas / 100.0)
        margem_contribuicao = preco - custo - tributos - comissoes
        lucro = margem_contribuicao - despesas
        margem_lucro_pct = (lucro / preco * 100.0) if preco > 0 else 0.0
        return {
            "preco_venda": round(preco, 2),
            "custo_unitario": round(custo, 2),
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
        depreciacao_despesas: float | None = None,
    ) -> dict[str, float | int | bool]:
        """Calcula Ponto de Equilíbrio Contábil e Financeiro (Sebrae, seção 2)."""
        ticket = para_float(ticket_medio)
        custo_var = para_float(custo_variavel_unitario)
        gastos_fixos = self.despesas_fixas_mensais + (
            self.mod_mensal + self.cif_mensal if incluir_mod_cif_nos_fixos else 0.0
        )

        if incluir_mod_cif_nos_fixos:
            depreciacao_escopo = self.depreciacao_mensal
        elif depreciacao_despesas is not None:
            depreciacao_escopo = min(
                max(0.0, para_float(depreciacao_despesas)),
                self.despesas_fixas_mensais,
            )
        else:
            # Sem a divisão exata entre CIF e despesas, desconta só a parcela garantida nas despesas.
            depreciacao_escopo = max(0.0, self.depreciacao_mensal - self.cif_mensal)

        gf_financeiro = max(0.0, gastos_fixos - depreciacao_escopo)
        pct_variavel = (self.tributos_percentual + self.comissao_percentual) / 100.0
        mcu = ticket - (custo_var + ticket * pct_variavel)

        if ticket <= 0 or mcu <= 0:
            return {
                "viavel": False,
                "gastos_fixos_contabil": round(gastos_fixos, 2),
                "gastos_fixos_financeiro": round(gf_financeiro, 2),
                "mcu": round(mcu, 2),
                "pe_contabil": 0,
                "pe_contabil_exato": 0.0,
                "pe_financeiro": 0,
                "pe_financeiro_exato": 0.0,
                "fat_pe_contabil": 0.0,
                "fat_pe_financeiro": 0.0,
            }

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
            "fat_pe_contabil": round(pe_cont_exato * ticket, 2),
            "fat_pe_financeiro": round(pe_fin_exato * ticket, 2),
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
        horas_brutas = dados.get("horas_produtivas_mes")
        horas = (
            100.0
            if horas_brutas is None or texto_limpo(horas_brutas) == ""
            else para_float(horas_brutas)
        )
        return cls(
            id=texto_limpo(dados.get("id")) or "CFG-001",
            faturamento_medio_mensal=para_float(dados.get("faturamento_medio_mensal")),
            mod_mensal=para_float(dados.get("mod_mensal")),
            cif_mensal=para_float(dados.get("cif_mensal")),
            horas_produtivas_mes=horas,
            despesas_fixas_mensais=para_float(dados.get("despesas_fixas_mensais")),
            depreciacao_mensal=para_float(dados.get("depreciacao_mensal")),
            tributos_percentual=para_float(dados.get("tributos_percentual")),
            comissao_percentual=para_float(dados.get("comissao_percentual")),
            lucro_desejado_percentual=para_float(dados.get("lucro_desejado_percentual")),
            atualizado_em=texto_limpo(dados.get("atualizado_em")),
        )
