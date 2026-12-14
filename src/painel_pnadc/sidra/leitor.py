"""Converte a resposta da API de agregados em ``Serie``."""

from __future__ import annotations

from typing import Any

from painel_pnadc.catalogo import FonteSidra, Indicador
from painel_pnadc.modelos import Chave, Observacao, Serie
from painel_pnadc.territorios import POR_CHAVE

# Convenções do IBGE: "..." dado não disponível, ".." não se aplica, "X" inibido por sigilo.
SEM_DADO = frozenset({"...", "..", "X", "x", ""})
ZERO_ABSOLUTO = "-"
UNIDADES_NO_SIDRA = {"%": "%", "R$": "Reais", "índice": "Índice"}


class ErroLeitura(ValueError):
    """A resposta do SIDRA não corresponde ao que o catálogo descreve."""


def numero(bruto: str) -> float | None:
    """Interpreta um valor do SIDRA; símbolo desconhecido é erro, não ausência."""
    texto = bruto.strip()
    if texto in SEM_DADO:
        return None
    if texto == ZERO_ABSOLUTO:
        return 0.0
    try:
        return float(texto)
    except ValueError as erro:
        raise ErroLeitura(f"valor desconhecido no SIDRA: {bruto!r}") from erro


def ler_serie(indicador: Indicador, fonte: FonteSidra, corpo: list[dict[str, Any]]) -> Serie:
    """Lê valor e CV, conferindo nome, unidade e categoria contra o catálogo."""
    rotulo = f"{indicador.id} (tabela {fonte.tabela})"
    try:
        variaveis = {str(v["id"]): v for v in corpo}
        valor = variaveis[fonte.variavel]
        cv = variaveis[fonte.variavel_cv]
    except KeyError as erro:
        raise ErroLeitura(f"{rotulo}: variável {erro} ausente na resposta") from erro

    _conferir(rotulo, valor, fonte.nome_variavel, UNIDADES_NO_SIDRA[indicador.unidade])
    _conferir(rotulo, cv, f"Coeficiente de variação - {fonte.nome_variavel}", "%")

    valores = _celulas(rotulo, valor, fonte.categoria)
    cvs = _celulas(rotulo, cv, fonte.categoria)
    return Serie(
        indicador.id,
        {chave: Observacao(v, cvs.get(chave)) for chave, v in valores.items()},
    )


def _conferir(rotulo: str, variavel: dict[str, Any], nome: str, unidade: str) -> None:
    if not str(variavel.get("variavel", "")).startswith(nome):
        raise ErroLeitura(f"{rotulo}: a variável agora se chama {variavel.get('variavel')!r}")
    if variavel.get("unidade") != unidade:
        raise ErroLeitura(f"{rotulo}: unidade {variavel.get('unidade')!r}, esperado {unidade!r}")


def _celulas(
    rotulo: str, variavel: dict[str, Any], categoria: tuple[str, str] | None
) -> dict[Chave, float | None]:
    resultados = variavel.get("resultados", [])
    if len(resultados) != 1:
        raise ErroLeitura(f"{rotulo}: esperado 1 resultado, vieram {len(resultados)}")
    resultado = resultados[0]
    vistas = {
        (str(c["id"]), codigo)
        for c in resultado.get("classificacoes", [])
        for codigo in c["categoria"]
    }
    if vistas != ({categoria} if categoria else set()):
        raise ErroLeitura(f"{rotulo}: classificação inesperada {sorted(vistas)}")

    celulas: dict[Chave, float | None] = {}
    for serie in resultado["series"]:
        local = serie["localidade"]
        territorio = POR_CHAVE.get((local["nivel"]["id"], str(local["id"])))
        if territorio is None:
            raise ErroLeitura(f"{rotulo}: território desconhecido {local.get('nome')!r}")
        for periodo, bruto in serie["serie"].items():
            celulas[(territorio.sigla, str(periodo))] = numero(str(bruto))
    return celulas
