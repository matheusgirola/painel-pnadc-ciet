"""Uma API do IBGE de mentira, completa e coerente, que cada teste pode estragar."""

from __future__ import annotations

import copy
import re
from collections.abc import Callable
from pathlib import Path

import httpx
import pytest
import respx

from painel_pnadc.catalogo import FonteSidra, indicadores_de
from painel_pnadc.periodos import PERIODICIDADES, grade
from painel_pnadc.sidra.cliente import URL_BASE, ClienteSidra
from painel_pnadc.sidra.leitor import UNIDADES_NO_SIDRA
from painel_pnadc.territorios import TERRITORIOS

FIM = {"trimestral": "202603", "anual": "2025"}
PARTICIPACAO, NIVEL = 60.0, 54.0  # desocupação coerente: 10,0


def _valor(indicador, n_territorio: int, n_periodo: int) -> str:
    oscilacao = (n_periodo % 3) * 0.1
    fixos = {
        "participacao": PARTICIPACAO,
        "nivel_ocupacao": NIVEL,
        "desocupacao": 10.0,
    }
    if indicador.id in fixos:
        return f"{fixos[indicador.id]:.1f}"
    if indicador.unidade == "%":
        return f"{20 + n_territorio * 0.5 + oscilacao:.1f}"
    if indicador.unidade == "índice":
        return f"{0.45 + n_territorio * 0.002 + oscilacao / 100:.3f}"
    return f"{2000 + n_territorio * 50 + n_periodo % 3 * 10}"


def corpo_sidra(indicador, fonte: FonteSidra, fim: str) -> list[dict]:
    lacunas = {p for lacuna in fonte.lacunas for p in lacuna.periodos}
    periodos = [p for p in grade(fonte.inicio, fim) if p not in lacunas]
    classificacoes = (
        [{"id": fonte.categoria[0], "nome": "x", "categoria": {fonte.categoria[1]: "Total"}}]
        if fonte.categoria
        else []
    )

    def variavel(codigo, nome, unidade, celula):
        series = [
            {
                "localidade": {"id": t.codigo, "nivel": {"id": t.nivel}, "nome": t.nome},
                "serie": {p: celula(nt, np) for np, p in enumerate(periodos)},
            }
            for nt, t in enumerate(TERRITORIOS)
        ]
        resultado = {"classificacoes": classificacoes, "series": series}
        return {"id": codigo, "variavel": nome, "unidade": unidade, "resultados": [resultado]}

    return [
        variavel(
            fonte.variavel,
            fonte.nome_variavel,
            UNIDADES_NO_SIDRA[indicador.unidade],
            lambda nt, np: _valor(indicador, nt, np),
        ),
        variavel(
            fonte.variavel_cv,
            f"Coeficiente de variação - {fonte.nome_variavel}",
            "%",
            lambda nt, np: "4.2",
        ),
    ]


class ApiFalsa:
    """Responde por (tabela, variável); ``estragar`` altera uma resposta."""

    def __init__(self) -> None:
        self.modificacao = "18/11/2026"
        self.fim = dict(FIM)
        self.downloads = 0
        self._estragos: dict[str, Callable[[list[dict]], None]] = {}

    def estragar(self, id_indicador: str, periodicidade: str, mudanca) -> None:
        self._estragos[f"{periodicidade}/{id_indicador}"] = mudanca

    def responder(self, pedido: httpx.Request) -> httpx.Response:
        caminho = pedido.url.path
        tabela = re.search(r"/agregados/(\d+)/", caminho).group(1)
        if caminho.endswith("/periodos"):
            return httpx.Response(200, json=self._periodos(tabela))
        self.downloads += 1
        variavel = re.search(r"/variaveis/(\d+)", caminho).group(1)
        for periodicidade in PERIODICIDADES:
            for indicador, fonte in indicadores_de(periodicidade):
                if (fonte.tabela, fonte.variavel) == (tabela, variavel):
                    corpo = copy.deepcopy(corpo_sidra(indicador, fonte, self.fim[periodicidade]))
                    if mudanca := self._estragos.get(f"{periodicidade}/{indicador.id}"):
                        mudanca(corpo)
                    return httpx.Response(200, json=corpo)
        return httpx.Response(404)

    def _periodos(self, tabela: str) -> list[dict]:
        for periodicidade in PERIODICIDADES:
            for _, fonte in indicadores_de(periodicidade):
                if fonte.tabela == tabela:
                    fim = self.fim[periodicidade]
                    return [{"id": fim, "modificacao": self.modificacao}]
        raise AssertionError(f"tabela fora do catálogo: {tabela}")


@pytest.fixture
def api():
    falsa = ApiFalsa()
    with respx.mock(assert_all_called=False) as rotas:
        rotas.get(url__startswith=URL_BASE).mock(side_effect=falsa.responder)
        yield falsa


@pytest.fixture
def cliente():
    with httpx.Client() as http:
        yield ClienteSidra(http, dormir=lambda _: None)


@pytest.fixture
def raiz() -> Path:
    return Path(__file__).resolve().parents[1]
