"""Territórios do painel, com os códigos do IBGE."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Nivel = Literal["N1", "N2", "N3"]


@dataclass(frozen=True, slots=True)
class Territorio:
    codigo: str
    nome: str
    sigla: str
    nivel: Nivel


BRASIL = Territorio("1", "Brasil", "BR", "N1")
NORDESTE = Territorio("2", "Nordeste", "NE", "N2")

_UFS = """
11 RO Rondônia
12 AC Acre
13 AM Amazonas
14 RR Roraima
15 PA Pará
16 AP Amapá
17 TO Tocantins
21 MA Maranhão
22 PI Piauí
23 CE Ceará
24 RN Rio Grande do Norte
25 PB Paraíba
26 PE Pernambuco
27 AL Alagoas
28 SE Sergipe
29 BA Bahia
31 MG Minas Gerais
32 ES Espírito Santo
33 RJ Rio de Janeiro
35 SP São Paulo
41 PR Paraná
42 SC Santa Catarina
43 RS Rio Grande do Sul
50 MS Mato Grosso do Sul
51 MT Mato Grosso
52 GO Goiás
53 DF Distrito Federal
"""


def _ler_ufs() -> tuple[Territorio, ...]:
    ufs = []
    for linha in _UFS.strip().splitlines():
        codigo, sigla, nome = linha.split(" ", 2)
        ufs.append(Territorio(codigo, nome, sigla, "N3"))
    return tuple(ufs)


UFS: tuple[Territorio, ...] = _ler_ufs()
TERRITORIOS: tuple[Territorio, ...] = (BRASIL, NORDESTE, *UFS)
POR_SIGLA: dict[str, Territorio] = {t.sigla: t for t in TERRITORIOS}
POR_CHAVE: dict[tuple[str, str], Territorio] = {(t.nivel, t.codigo): t for t in TERRITORIOS}

PIAUI = POR_SIGLA["PI"]
# Linhas do gráfico, na ordem da legenda.
SERIES_DO_GRAFICO: tuple[Territorio, ...] = (PIAUI, NORDESTE, BRASIL)
