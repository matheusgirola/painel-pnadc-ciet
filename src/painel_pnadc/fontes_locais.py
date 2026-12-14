"""Entrada de agregados calculados dos microdados, fora do GitHub.

Os microdados têm ~15 GB e nunca são versionados. O que entra aqui é só a tabela final,
um CSV por indicador em ``dados/locais/``, com as colunas ``indicador, periodo, sigla,
valor, cv``. O indicador precisa estar no catálogo com uma ``FonteLocal``.
"""

from __future__ import annotations

from pathlib import Path

from painel_pnadc.armazenamento import ErroArquivo, ler_csv
from painel_pnadc.catalogo import FonteLocal, Indicador
from painel_pnadc.modelos import Serie


def ler_fonte_local(indicador: Indicador, fonte: FonteLocal, pasta: Path) -> Serie:
    caminho = pasta / fonte.arquivo
    if not caminho.exists():
        raise ErroArquivo(f"{indicador.id}: falta o arquivo {caminho}")
    conjunto = ler_csv(caminho)
    if set(conjunto) != {indicador.id}:
        raise ErroArquivo(f"{fonte.arquivo}: esperado só {indicador.id!r}, veio {sorted(conjunto)}")
    return conjunto[indicador.id]
