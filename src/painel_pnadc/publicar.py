"""Monta o site publicado: copia ``site/`` e gera os dados que ele lê.

O navegador só desenha. Ranking, períodos, lacunas e sinais de precisão saem prontos daqui,
onde são testados.
"""

from __future__ import annotations

import csv
import io
import json
import shutil
from typing import TYPE_CHECKING, Any

from painel_pnadc import textos
from painel_pnadc.armazenamento import Manifesto, gravar_texto, ler_csv, ler_manifesto
from painel_pnadc.catalogo import (
    CV_ALERTA,
    PANDEMIA_ANUAL,
    PANDEMIA_TRIMESTRAL,
    Fonte,
    Indicador,
    indicadores_de,
)
from painel_pnadc.nota import montar
from painel_pnadc.periodos import (
    PERIODICIDADES,
    Periodicidade,
    ano_anterior,
    rotulo,
    rotulo_curto,
)
from painel_pnadc.ranking import Posicao, ranquear
from painel_pnadc.territorios import BRASIL, NORDESTE, PIAUI, SERIES_DO_GRAFICO, TERRITORIOS

if TYPE_CHECKING:
    from pathlib import Path

    from painel_pnadc.atualizacao import Pastas
    from painel_pnadc.modelos import Conjunto, Serie

# Marca a pasta gerada: só o que tem este arquivo pode ser apagado e refeito.
MARCA = ".gerado-pelo-painel"
PANDEMIA: dict[Periodicidade, tuple[str, ...]] = {
    "trimestral": PANDEMIA_TRIMESTRAL,
    "anual": PANDEMIA_ANUAL,
}


class ErroPublicacao(RuntimeError):
    """Falta algo para montar o site."""


def construir(origem: Path, pastas: Pastas, destino: Path) -> None:
    """Refaz ``destino`` com o site completo. Nada é apagado se os dados tiverem problema."""
    manifesto = ler_manifesto(pastas.manifesto)
    if manifesto is None:
        raise ErroPublicacao(f"{pastas.manifesto} não existe. Rode `painel atualizar`.")
    if not (origem / "index.html").exists():
        raise ErroPublicacao(f"{origem} não contém o site (falta index.html)")
    arquivos = _arquivos_de_dados(pastas, manifesto)
    _limpar(destino)
    shutil.copytree(origem, destino, dirs_exist_ok=True)
    for nome, conteudo in arquivos.items():
        gravar_texto(destino / "dados" / nome, conteudo)
    gravar_texto(destino / MARCA, "")


def _limpar(destino: Path) -> None:
    if not destino.exists() or not any(destino.iterdir()):
        return
    if not (destino / MARCA).exists():
        raise ErroPublicacao(f"{destino} tem arquivos que o painel não gerou; escolha outra pasta")
    shutil.rmtree(destino)


def _arquivos_de_dados(pastas: Pastas, manifesto: Manifesto) -> dict[str, str]:
    arquivos = {"nota.json": _json(montar())}
    for periodicidade in PERIODICIDADES:
        conjunto = ler_csv(pastas.csv(periodicidade))
        arquivos[f"{periodicidade}.json"] = _json(
            montar_aba(conjunto, periodicidade, manifesto.atualizado_em.date().isoformat())
        )
        for indicador, _ in indicadores_de(periodicidade):
            nome = nome_csv(periodicidade, indicador)
            arquivos[nome] = csv_para_planilha(indicador, conjunto[indicador.id])
    return arquivos


def _json(dados: dict[str, Any]) -> str:
    return json.dumps(dados, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n"


def montar_aba(
    conjunto: Conjunto, periodicidade: Periodicidade, atualizado_em: str
) -> dict[str, Any]:
    """Tudo que uma aba de dados mostra."""
    faltando = [i.id for i, _ in indicadores_de(periodicidade) if i.id not in conjunto]
    if faltando:
        raise ErroPublicacao(f"{periodicidade}: sem dados de {', '.join(faltando)}")
    return {
        "periodicidade": periodicidade,
        "atualizado_em": atualizado_em,
        "cv_alerta": CV_ALERTA,
        "territorios": [{"sigla": t.sigla, "nome": t.nome} for t in SERIES_DO_GRAFICO],
        "indicadores": [
            _indicador(i, fonte, conjunto[i.id], periodicidade)
            for i, fonte in indicadores_de(periodicidade)
        ],
    }


def _indicador(
    indicador: Indicador, fonte: Fonte, serie: Serie, periodicidade: Periodicidade
) -> dict[str, Any]:
    ultimo = serie.ultimo_periodo
    periodos = serie.grade(fonte.inicio)
    ranking = ranquear(serie, ultimo)
    texto = textos.INDICADORES[indicador.id]
    return {
        "id": indicador.id,
        "nome": indicador.nome,
        "unidade": indicador.unidade,
        "casas": indicador.casas,
        "definicao": texto.definicao,
        "precos": _precos(indicador, periodicidade, ultimo),
        "fonte": {"descricao": fonte.descricao, "url": fonte.url},
        "csv": nome_csv(periodicidade, indicador),
        "ultimo": {"rotulo": rotulo(ultimo), "curto": rotulo_curto(ultimo)},
        "cartoes": [_cartao(serie, t.sigla, t.nome, ultimo) for t in (PIAUI, NORDESTE, BRASIL)],
        "posicao_piaui": _posicao_piaui(ranking),
        "ranking": [_linha(p) for p in ranking],
        "referencias": [
            {
                "sigla": t.sigla,
                "nome": t.nome,
                "valor": serie.valor(t.sigla, ultimo),
                **_precisao(serie.cv(t.sigla, ultimo)),
            }
            for t in (BRASIL, NORDESTE)
        ],
        "periodos": [{"rotulo": rotulo(p), "curto": rotulo_curto(p)} for p in periodos],
        "series": {
            t.sigla: {
                "valores": [serie.valor(t.sigla, p) for p in periodos],
                "cvs": [serie.cv(t.sigla, p) for p in periodos],
            }
            for t in SERIES_DO_GRAFICO
        },
        "pandemia": _faixa(periodos, PANDEMIA[periodicidade]),
        "lacunas": [lacuna.motivo for lacuna in fonte.lacunas],
    }


def _precos(indicador: Indicador, periodicidade: Periodicidade, ultimo: str) -> str | None:
    if not indicador.monetario:
        return None
    if periodicidade == "trimestral":
        return f"Valores reais, a preços do {rotulo(ultimo)}"
    return f"Valores reais, a preços médios de {rotulo(ultimo)}"


def _precisao(cv: float | None) -> dict[str, Any]:
    return {"cv": cv, "alerta": cv is not None and cv >= CV_ALERTA}


def _cartao(serie: Serie, sigla: str, nome: str, ultimo: str) -> dict[str, Any]:
    antes = ano_anterior(ultimo)
    return {
        "sigla": sigla,
        "nome": nome,
        "valor": serie.valor(sigla, ultimo),
        **_precisao(serie.cv(sigla, ultimo)),
        "antes": {"curto": rotulo_curto(antes), "valor": serie.valor(sigla, antes)},
    }


def _linha(p: Posicao) -> dict[str, Any]:
    return {
        "posicao": p.posicao,
        "empate": p.empate,
        "sigla": p.territorio.sigla,
        "nome": p.territorio.nome,
        "valor": p.valor,
        **_precisao(p.cv),
    }


def _posicao_piaui(ranking: list[Posicao]) -> dict[str, Any] | None:
    for p in ranking:
        if p.territorio == PIAUI:
            return {"posicao": p.posicao, "total": len(ranking), "empate": p.empate}
    return None


def _faixa(periodos: list[str], pandemia: tuple[str, ...]) -> dict[str, Any] | None:
    """Primeiro e último período sombreados, como posições na grade do gráfico."""
    dentro = [n for n, p in enumerate(periodos) if p in pandemia]
    if not dentro:
        return None
    inicio, fim = dentro[0], dentro[-1]
    return {
        "inicio": inicio,
        "fim": fim,
        "rotulo": f"{rotulo(periodos[inicio])} a {rotulo(periodos[fim])}",
    }


def nome_csv(periodicidade: Periodicidade, indicador: Indicador) -> str:
    return f"pnadc_{periodicidade}_{indicador.id}.csv"


def csv_para_planilha(indicador: Indicador, serie: Serie) -> str:
    """Série de todos os territórios, no formato que o Excel em português abre direto."""

    def numero(valor: float | None, casas: int) -> str:
        return "" if valor is None else f"{valor:.{casas}f}".replace(".", ",")

    saida = io.StringIO()
    escritor = csv.writer(saida, delimiter=";", lineterminator="\r\n")
    escritor.writerow(("periodo", "sigla", "territorio", f"valor ({indicador.unidade})", "cv (%)"))
    for periodo in serie.periodos_com_dado:
        for t in TERRITORIOS:
            valor = serie.valor(t.sigla, periodo)
            if valor is not None:
                escritor.writerow(
                    (
                        rotulo_curto(periodo),
                        t.sigla,
                        t.nome,
                        numero(valor, indicador.casas),
                        numero(serie.cv(t.sigla, periodo), 1),
                    )
                )
    return "﻿" + saida.getvalue()
