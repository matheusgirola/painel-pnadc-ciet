"""Leitura e gravação dos CSV versionados e do manifesto de atualização."""

from __future__ import annotations

import csv
import io
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from pydantic import BaseModel

from painel_pnadc.catalogo import POR_ID, indicadores_de
from painel_pnadc.modelos import Conjunto, Observacao, Serie
from painel_pnadc.periodos import Periodicidade, grade
from painel_pnadc.territorios import POR_SIGLA, TERRITORIOS

if TYPE_CHECKING:
    from collections.abc import Iterator

COLUNAS = ("indicador", "periodo", "sigla", "valor", "cv")
ORDEM_TERRITORIO = {t.sigla: n for n, t in enumerate(TERRITORIOS)}


class ErroArquivo(ValueError):
    """CSV fora do esquema esperado."""


class VersaoTabela(BaseModel):
    modificacao: str
    ultimo_periodo: str


class Manifesto(BaseModel):
    """O que foi baixado, e quando. Comparado com a API para saber se há novidade."""

    verificado_em: datetime
    atualizado_em: datetime
    tabelas: dict[str, VersaoTabela]


def ler_manifesto(caminho: Path) -> Manifesto | None:
    if not caminho.exists():
        return None
    return Manifesto.model_validate_json(caminho.read_text(encoding="utf-8"))


def gravar_texto(caminho: Path, texto: str) -> None:
    """Grava por arquivo temporário: uma interrupção não deixa o destino pela metade."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_name(caminho.name + ".tmp")
    temporario.write_text(texto, encoding="utf-8", newline="\n")
    temporario.replace(caminho)


def gravar_manifesto(caminho: Path, manifesto: Manifesto) -> None:
    gravar_texto(caminho, manifesto.model_dump_json(indent=2) + "\n")


def conjunto_para_csv(conjunto: Conjunto, periodicidade: Periodicidade) -> str:
    """CSV em ordem estável, para o diff do Git mostrar só o que mudou."""
    saida = io.StringIO()
    escritor = csv.writer(saida, lineterminator="\n")
    escritor.writerow(COLUNAS)
    for indicador, _ in indicadores_de(periodicidade):
        serie = conjunto.get(indicador.id)
        if serie is None:
            continue
        for (sigla, periodo), obs in sorted(
            serie.dados.items(), key=lambda i: (i[0][1], ORDEM_TERRITORIO[i[0][0]])
        ):
            if obs.valor is None:
                continue
            valor = f"{obs.valor:.{indicador.casas}f}"
            escritor.writerow(
                (indicador.id, periodo, sigla, valor, "" if obs.cv is None else f"{obs.cv:.1f}")
            )
    return saida.getvalue()


def ler_csv(caminho: Path) -> Conjunto:
    """Lê um CSV no esquema do painel, recusando linha fora dele."""
    conjunto: Conjunto = {}
    with caminho.open(encoding="utf-8", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        if tuple(leitor.fieldnames or ()) != COLUNAS:
            raise ErroArquivo(f"{caminho.name}: colunas {leitor.fieldnames}, esperado {COLUNAS}")
        for linha, (indicador, periodo, sigla, obs) in _linhas(caminho, leitor):
            serie = conjunto.setdefault(indicador, Serie(indicador))
            if (sigla, periodo) in serie.dados:
                raise ErroArquivo(f"{caminho.name}, linha {linha}: registro repetido")
            serie.dados[(sigla, periodo)] = obs
    return conjunto


def _linhas(
    caminho: Path, leitor: csv.DictReader[str]
) -> Iterator[tuple[int, tuple[str, str, str, Observacao]]]:
    for linha, registro in enumerate(leitor, start=2):
        try:
            indicador, periodo, sigla = (registro[c] for c in COLUNAS[:3])
            if indicador not in POR_ID:
                raise ValueError(f"indicador fora do catálogo: {indicador!r}")
            if sigla not in POR_SIGLA:
                raise ValueError(f"território desconhecido: {sigla!r}")
            grade(periodo, periodo)  # só para validar o formato
            obs = Observacao(float(registro["valor"]), float(registro["cv"] or "nan"))
            if obs.cv is not None and obs.cv != obs.cv:  # NaN: CV não informado
                obs = Observacao(obs.valor, None)
        except (TypeError, ValueError) as erro:
            raise ErroArquivo(f"{caminho.name}, linha {linha}: {erro}") from erro
        yield linha, (indicador, periodo, sigla, obs)
