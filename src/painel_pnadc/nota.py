"""Monta a nota metodológica a partir dos textos, do catálogo e dos limiares do código.

``montar`` devolve dados simples, prontos para virar JSON no site. ``em_markdown`` gera a versão
de leitura em ``docs/nota_metodologica.md``.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from painel_pnadc import textos
from painel_pnadc.catalogo import (
    CV_ALERTA,
    INDICADORES,
    PANDEMIA_ANUAL,
    PANDEMIA_TRIMESTRAL,
    Fonte,
    FonteLocal,
    Indicador,
)
from painel_pnadc.periodos import PERIODICIDADES, Periodicidade, rotulo
from painel_pnadc.territorios import UFS
from painel_pnadc.validacao import FATOR_SALTO, TOLERANCIA_COERENCIA

UNIDADES = {"%": "porcentagem", "R$": "reais por mês", "índice": "índice de 0 a 1"}


def montar() -> dict[str, Any]:
    """A nota completa, na ordem em que o painel a exibe."""
    return {
        "apresentacao": textos.APRESENTACAO,
        "secoes": [
            {
                "id": secao.id,
                "titulo": secao.titulo,
                "paragrafos": [_preencher(p) for p in secao.paragrafos],
                "citacoes": [str(c) for c in secao.citacoes],
            }
            for secao in textos.SECOES
        ],
        "indicadores": [_indicador(i) for i in INDICADORES],
        "parametros": [{"parametro": p, "valor": v} for p, v in _parametros()],
        "referencias": [
            asdict(r) for r in sorted(textos.REFERENCIAS.values(), key=lambda r: r.abnt)
        ],
    }


def _preencher(paragrafo: str) -> str:
    return paragrafo.replace("{cv_alerta}", f"{CV_ALERTA:.0f}")


def _indicador(indicador: Indicador) -> dict[str, Any]:
    texto = textos.INDICADORES[indicador.id]
    return {
        "id": indicador.id,
        "nome": indicador.nome,
        "unidade": UNIDADES[indicador.unidade],
        "definicao": texto.definicao,
        "formula": asdict(texto.formula),
        "leitura": texto.leitura,
        "limitacoes": list(texto.limitacoes),
        "variaveis": [{"codigo": c, "descricao": d} for c, d in texto.variaveis],
        "citacoes": [str(c) for c in texto.citacoes],
        "fontes": [
            _fonte(periodicidade, fonte)
            for periodicidade in PERIODICIDADES
            if (fonte := indicador.fonte(periodicidade)) is not None
        ],
    }


def _fonte(periodicidade: Periodicidade, fonte: Fonte) -> dict[str, Any]:
    return {
        "periodicidade": periodicidade,
        "descricao": fonte.descricao,
        "tabela": None if isinstance(fonte, FonteLocal) else fonte.tabela,
        "url": fonte.url,
        "inicio": rotulo(fonte.inicio),
        "lacunas": [lacuna.motivo for lacuna in fonte.lacunas],
    }


def _parametros() -> list[tuple[str, str]]:
    def intervalo(periodos: tuple[str, ...]) -> str:
        return f"{rotulo(periodos[0])} a {rotulo(periodos[-1])}"

    return [
        ("Territórios", f"Brasil, Nordeste e {len(UFS)} Unidades da Federação"),
        ("Ordem do ranking", "do maior para o menor valor publicado; empates dividem a posição"),
        ("Sinal de atenção no CV", f"CV de {_numero(CV_ALERTA)}% ou mais"),
        ("Preços, série trimestral", "trimestre mais recente"),
        ("Preços, série anual", "média do último ano"),
        ("Sombreado da pandemia, trimestral", intervalo(PANDEMIA_TRIMESTRAL)),
        ("Sombreado da pandemia, anual", intervalo(PANDEMIA_ANUAL)),
        (
            "Variação que suspende a publicação",
            f"acima de {_numero(FATOR_SALTO)} vez a maior já observada em qualquer território",
        ),
        (
            "Tolerância de coerência entre desocupação, participação e ocupação",
            f"{_numero(TOLERANCIA_COERENCIA)} ponto percentual",
        ),
    ]


def _numero(valor: float) -> str:
    return f"{valor:g}".replace(".", ",")


def em_markdown() -> str:
    """Versão de leitura da nota. Gerada: não editar à mão."""
    nota = montar()
    linhas = [
        "<!-- Gerado por `uv run painel nota`. Para mudar o texto, edite textos.py. -->",
        "",
        "# Nota metodológica",
        "",
        nota["apresentacao"],
    ]
    for secao in nota["secoes"]:
        linhas += ["", f"## {secao['titulo']}"]
        for paragrafo in secao["paragrafos"]:
            linhas += ["", paragrafo]
        linhas += _citacoes_md(secao["citacoes"])
    linhas += ["", "## Indicadores"]
    for indicador in nota["indicadores"]:
        linhas += _indicador_md(indicador)
    linhas += ["", "## Parâmetros adotados", "", "| Parâmetro | Valor adotado |", "|---|---|"]
    linhas += [f"| {p['parametro']} | {p['valor']} |" for p in nota["parametros"]]
    linhas += ["", "## Referências"]
    for referencia in nota["referencias"]:
        linhas += ["", f"{referencia['abnt']} Disponível em: <{referencia['url']}>."]
    return "\n".join(linhas) + "\n"


def _citacoes_md(citacoes: list[str]) -> list[str]:
    return ["", f"Fonte: {'; '.join(c.strip('()') for c in citacoes)}."] if citacoes else []


def _indicador_md(indicador: dict[str, Any]) -> list[str]:
    formula = indicador["formula"]
    linhas = [
        "",
        f"### {indicador['nome']}",
        "",
        indicador["definicao"],
        "",
        f"**Cálculo:** ({formula['numerador']}) ÷ ({formula['denominador']}), "
        f"{formula['resultado']}.",
        "",
        f"**Leitura:** {indicador['leitura']}",
        "",
        "**Cuidados:**",
        "",
        *(f"- {limitacao}" for limitacao in indicador["limitacoes"]),
        "",
        "**Dados:**",
        "",
    ]
    for fonte in indicador["fontes"]:
        origem = f"[{fonte['descricao']}]({fonte['url']})" if fonte["url"] else fonte["descricao"]
        artigo = "o " if fonte["periodicidade"] == "trimestral" else ""
        lacunas = "".join(f" {motivo}" for motivo in fonte["lacunas"])
        linhas.append(
            f"- {fonte['periodicidade'].capitalize()}: {origem}, "
            f"desde {artigo}{fonte['inicio']}.{lacunas}"
        )
    variaveis = "; ".join(f"`{v['codigo']}` ({v['descricao']})" for v in indicador["variaveis"])
    linhas += ["", f"**Variáveis nos microdados:** {variaveis}."]
    return linhas + _citacoes_md(indicador["citacoes"])
