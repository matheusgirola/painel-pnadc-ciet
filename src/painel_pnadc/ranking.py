"""Ranking das UFs, do maior para o menor valor."""

from __future__ import annotations

from dataclasses import dataclass

from painel_pnadc.modelos import Serie
from painel_pnadc.territorios import UFS, Territorio


@dataclass(frozen=True, slots=True)
class Posicao:
    posicao: int
    territorio: Territorio
    valor: float
    cv: float | None
    empate: bool


def ranquear(serie: Serie, periodo: str) -> list[Posicao]:
    """Ordena as UFs; valores publicados iguais dividem a mesma posição (1, 2, 2, 4)."""
    valores = [(uf, v) for uf in UFS if (v := serie.valor(uf.sigla, periodo)) is not None]
    valores.sort(key=lambda item: -item[1])  # ordenação estável: empate segue a ordem das UFs
    todos = [v for _, v in valores]
    return [
        Posicao(
            posicao=todos.index(valor) + 1,
            territorio=uf,
            valor=valor,
            cv=serie.cv(uf.sigla, periodo),
            empate=todos.count(valor) > 1,
        )
        for uf, valor in valores
    ]
