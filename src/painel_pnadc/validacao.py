"""Regras que decidem se os dados baixados podem ir ao ar.

Dois graus de problema:

- ``erro``: o dado está incompleto ou incoerente. Nunca publica.
- ``alerta``: o dado é possível, mas raro o bastante para pedir um olhar humano. Bloqueia a
  publicação automática e pode ser liberado com ``--aceitar-revisao``.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from itertools import pairwise
from statistics import median
from typing import Literal

from painel_pnadc.catalogo import Fonte, Indicador, indicadores_de
from painel_pnadc.modelos import Conjunto, Serie
from painel_pnadc.periodos import Periodicidade
from painel_pnadc.territorios import TERRITORIOS

Gravidade = Literal["erro", "alerta"]

LIMITES = {"%": (0.0, 100.0), "R$": (100.0, 50_000.0), "índice": (0.0, 1.0)}

# Salto do último período frente à maior variação já vista em qualquer território. Comparar
# com o histórico do próprio território barraria 15 de 38 trimestres passados; assim, o
# único bloqueio depois de 2016 seria 2020T2, o choque da pandemia.
FATOR_SALTO = 1.5
# Parcela de valores antigos de uma taxa que pode mudar sem chamar atenção.
REVISAO_TOLERADA = 0.02
# A mudança de preço de referência multiplica a série por um fator pouco acima de 1.
FAIXA_REBASE = (0.95, 1.15)
# Três taxas arredondadas em 0,1 p.p.; o maior desvio observado em 2012-2026 foi 0,20.
TOLERANCIA_COERENCIA = 0.3

_SIGLAS = {t.sigla for t in TERRITORIOS}


@dataclass(frozen=True, slots=True)
class Problema:
    gravidade: Gravidade
    indicador: str
    mensagem: str

    def __str__(self) -> str:
        return f"[{self.gravidade}] {self.indicador}: {self.mensagem}"


def validar(
    novo: Conjunto, periodicidade: Periodicidade, anterior: Conjunto | None = None
) -> list[Problema]:
    """Todas as verificações de uma periodicidade. Lista vazia: pode publicar."""
    problemas: list[Problema] = []
    for indicador, fonte in indicadores_de(periodicidade):
        serie = novo.get(indicador.id)
        if serie is None or not serie.periodos_com_dado:
            problemas.append(Problema("erro", indicador.id, "série ausente ou vazia"))
            continue
        problemas += _cobertura(indicador, fonte, serie)
        problemas += _faixas(indicador, serie)
        antiga = (anterior or {}).get(indicador.id)
        if antiga is not None and antiga.periodos_com_dado:
            problemas += _regressao(indicador, antiga, serie)
            problemas += _revisao(indicador, antiga, serie)
            if serie.ultimo_periodo > antiga.ultimo_periodo:
                problemas += _salto(indicador, serie)
    problemas += _coerencia(novo)
    return problemas


def _cobertura(indicador: Indicador, fonte: Fonte, serie: Serie) -> Iterator[Problema]:
    if faltam := _SIGLAS - serie.territorios():
        yield Problema("erro", indicador.id, f"faltam territórios: {', '.join(sorted(faltam))}")
    primeiro = serie.periodos_com_dado[0]
    if primeiro < fonte.inicio:
        yield Problema(
            "erro", indicador.id, f"há dado em {primeiro}, antes do início {fonte.inicio}"
        )
    if serie.ultimo_periodo < fonte.inicio:
        return
    declaradas = {p for lacuna in fonte.lacunas for p in lacuna.periodos}
    for periodo in serie.grade(fonte.inicio):
        com_valor = {s for s in _SIGLAS if serie.valor(s, periodo) is not None}
        if periodo in declaradas:
            if com_valor:
                yield Problema(
                    "erro",
                    indicador.id,
                    f"{periodo} é lacuna declarada, mas a fonte passou a publicá-lo; "
                    "reveja a lacuna no catálogo",
                )
            continue
        if ausentes := _SIGLAS - com_valor:
            yield Problema(
                "erro",
                indicador.id,
                f"sem valor em {periodo} para {len(ausentes)} território(s): "
                f"{', '.join(sorted(ausentes)[:5])}; lacuna não declarada no catálogo",
            )
        if sem_cv := {s for s in com_valor if serie.cv(s, periodo) is None}:
            yield Problema("erro", indicador.id, f"sem CV em {periodo}: {sorted(sem_cv)[:5]}")


def _faixas(indicador: Indicador, serie: Serie) -> Iterator[Problema]:
    minimo, maximo = LIMITES[indicador.unidade]
    for (sigla, periodo), obs in serie.dados.items():
        if obs.valor is not None and not minimo <= obs.valor <= maximo:
            yield Problema(
                "erro", indicador.id, f"valor {obs.valor} fora da faixa em {sigla} {periodo}"
            )


def _regressao(indicador: Indicador, antiga: Serie, nova: Serie) -> Iterator[Problema]:
    if sumidos := set(antiga.periodos_com_dado) - set(nova.periodos_com_dado):
        yield Problema("erro", indicador.id, f"períodos sumiram: {', '.join(sorted(sumidos))}")


def _revisao(indicador: Indicador, antiga: Serie, nova: Serie) -> Iterator[Problema]:
    pares = [
        (obs.valor, novo)
        for (sigla, periodo), obs in antiga.dados.items()
        if obs.valor is not None and (novo := nova.valor(sigla, periodo)) is not None
    ]
    if not pares:
        return
    if indicador.monetario:
        fator = median(n / a for a, n in pares)
        if not FAIXA_REBASE[0] <= fator <= FAIXA_REBASE[1]:
            yield Problema(
                "alerta", indicador.id, f"a série em reais mudou por um fator de {fator:.3f}"
            )
        return
    parcela = sum(a != n for a, n in pares) / len(pares)
    if parcela > REVISAO_TOLERADA:
        yield Problema(
            "alerta", indicador.id, f"o IBGE revisou {parcela:.0%} dos valores já publicados"
        )


def _salto(indicador: Indicador, serie: Serie) -> Iterator[Problema]:
    ultimo = serie.ultimo_periodo
    maior_passada = 0.0
    recentes: dict[str, float] = {}
    for sigla in _SIGLAS:
        valores = [
            (p, v) for p in serie.periodos_com_dado if (v := serie.valor(sigla, p)) is not None
        ]
        for (_, antes), (periodo, depois) in pairwise(valores):
            # Em reais, variação relativa: o nível da série muda a cada divulgação.
            variacao = abs(depois / antes - 1) if indicador.monetario else abs(depois - antes)
            if periodo == ultimo:
                recentes[sigla] = variacao
            else:
                maior_passada = max(maior_passada, variacao)
    if not maior_passada:
        return
    saltos = sorted(s for s, v in recentes.items() if v > FATOR_SALTO * maior_passada)
    if saltos:
        yield Problema(
            "alerta",
            indicador.id,
            f"variação sem precedente em {ultimo}: {', '.join(saltos[:5])}",
        )


def _coerencia(conjunto: Conjunto) -> Iterator[Problema]:
    """Desocupação = 1 - nível da ocupação ÷ participação, por definição."""
    try:
        desocupacao, nivel, participacao = (
            conjunto[i] for i in ("desocupacao", "nivel_ocupacao", "participacao")
        )
    except KeyError:
        return  # a ausência da série já foi acusada
    for (sigla, periodo), obs in desocupacao.dados.items():
        n, p = nivel.valor(sigla, periodo), participacao.valor(sigla, periodo)
        if obs.valor is None or n is None or not p:
            continue
        if abs(obs.valor - 100 * (1 - n / p)) > TOLERANCIA_COERENCIA:
            yield Problema(
                "erro",
                "desocupacao",
                f"incoerente com nível da ocupação e participação em {sigla} {periodo}",
            )
