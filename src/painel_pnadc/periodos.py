"""Períodos no formato do SIDRA: ``202603`` é o 3º trimestre de 2026 e ``2025`` é o ano."""

from __future__ import annotations

from typing import Literal

Periodicidade = Literal["trimestral", "anual"]
PERIODICIDADES: tuple[Periodicidade, ...] = ("trimestral", "anual")

TRIMESTRES_POR_ANO = 4


def _partes(periodo: str) -> tuple[int, int]:
    """Separa ano e trimestre; em período anual o trimestre é 0."""
    if not periodo.isdigit() or len(periodo) not in (4, 6):
        raise ValueError(f"período inválido: {periodo!r}")
    ano = int(periodo[:4])
    if len(periodo) == 4:
        return ano, 0
    trimestre = int(periodo[4:])
    if not 1 <= trimestre <= TRIMESTRES_POR_ANO:
        raise ValueError(f"trimestre inválido em {periodo!r}")
    return ano, trimestre


def grade(inicio: str, fim: str) -> list[str]:
    """Todos os períodos de ``inicio`` a ``fim``, sem pular nenhum.

    O SIDRA simplesmente omite períodos que não publica. Comparar a resposta com esta
    grade é o que permite perceber a omissão.
    """
    ano_i, tri_i = _partes(inicio)
    ano_f, tri_f = _partes(fim)
    if (tri_i == 0) != (tri_f == 0):
        raise ValueError(f"períodos de periodicidades diferentes: {inicio} e {fim}")
    if (ano_i, tri_i) > (ano_f, tri_f):
        raise ValueError(f"início depois do fim: {inicio} > {fim}")
    if tri_i == 0:
        return [str(ano) for ano in range(ano_i, ano_f + 1)]
    return [
        f"{ano}{tri:02d}"
        for ano in range(ano_i, ano_f + 1)
        for tri in range(1, TRIMESTRES_POR_ANO + 1)
        if (ano_i, tri_i) <= (ano, tri) <= (ano_f, tri_f)
    ]


def rotulo(periodo: str) -> str:
    """Rótulo por extenso: ``3º trimestre de 2026`` ou ``2025``."""
    ano, trimestre = _partes(periodo)
    return f"{trimestre}º trimestre de {ano}" if trimestre else str(ano)


def rotulo_curto(periodo: str) -> str:
    """Rótulo para eixos e tabelas: ``3T2026`` ou ``2025``."""
    ano, trimestre = _partes(periodo)
    return f"{trimestre}T{ano}" if trimestre else str(ano)


def ano_anterior(periodo: str) -> str:
    """O mesmo período do ano anterior: ``202603`` vira ``202503``."""
    ano, _ = _partes(periodo)
    return f"{ano - 1}{periodo[4:]}"
