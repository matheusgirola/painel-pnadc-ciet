"""Linha de comando do painel."""

from __future__ import annotations

import logging
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Annotated, NoReturn

import typer

from painel_pnadc.armazenamento import ErroArquivo, gravar_texto, ler_manifesto
from painel_pnadc.atualizacao import Pastas, atualizar, consultar_versoes, tabelas_alteradas
from painel_pnadc.nota import em_markdown
from painel_pnadc.publicar import ErroPublicacao, construir
from painel_pnadc.sidra.cliente import ClienteSidra, ErroSidra
from painel_pnadc.sidra.leitor import ErroLeitura

app = typer.Typer(help="Painel PNADC do CIET.", no_args_is_help=True)

OpcaoDados = Annotated[Path, typer.Option("--dados", help="Pasta dos dados versionados.")]
OpcaoDestino = Annotated[Path, typer.Option("--destino", help="Pasta do site montado.")]
DADOS = Path("dados")
SITE = Path("site")
DESTINO = Path("_site")
NOTA = Path("docs/nota_metodologica.md")


@app.callback()
def configurar() -> None:
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")


@app.command()
def verificar(dados: OpcaoDados = DADOS) -> None:
    """Mostra quais tabelas o IBGE alterou desde a última carga. Não grava nada."""
    with ClienteSidra() as cliente:
        try:
            versoes = consultar_versoes(cliente)
        except ErroSidra as erro:
            _falhar(str(erro))
    alteradas = tabelas_alteradas(ler_manifesto(Pastas(dados).manifesto), versoes)
    if not alteradas:
        typer.echo("Nenhuma tabela mudou desde a última carga.")
        return
    for tabela in alteradas:
        versao = versoes[tabela]
        typer.echo(f"{tabela}: até {versao.ultimo_periodo}, modificada em {versao.modificacao}")


@app.command(name="atualizar")
def comando_atualizar(
    dados: OpcaoDados = DADOS,
    forcar: Annotated[
        bool, typer.Option("--forcar", help="Baixa mesmo sem mudança na fonte.")
    ] = False,
    aceitar_revisao: Annotated[
        bool,
        typer.Option("--aceitar-revisao", help="Publica apesar dos alertas. Erros ainda barram."),
    ] = False,
) -> None:
    """Baixa as séries, valida e, se tudo passar, substitui os dados."""
    with ClienteSidra() as cliente:
        try:
            resultado = atualizar(
                cliente, Pastas(dados), forcar=forcar, aceitar_revisao=aceitar_revisao
            )
        except (ErroSidra, ErroLeitura) as erro:
            _falhar(str(erro))
    for problema in resultado.problemas:
        typer.echo(str(problema), err=True)
    if not resultado.mudou_na_fonte:
        typer.echo("Sem novidade no IBGE.")
    elif resultado.gravou:
        typer.echo("Dados atualizados.")
    else:
        _falhar("Dados não publicados: a versão anterior foi mantida.")


@app.command(name="nota")
def comando_nota(
    destino: Annotated[Path, typer.Option("--destino", help="Arquivo a gravar.")] = NOTA,
) -> None:
    """Gera a versão de leitura da nota metodológica."""
    gravar_texto(destino, em_markdown())
    typer.echo(f"Nota gravada em {destino}.")


@app.command(name="construir")
def comando_construir(dados: OpcaoDados = DADOS, destino: OpcaoDestino = DESTINO) -> None:
    """Monta o site publicado em ``_site/``."""
    _construir(dados, destino)
    typer.echo(f"Site montado em {destino}.")


@app.command()
def servir(
    dados: OpcaoDados = DADOS,
    destino: OpcaoDestino = DESTINO,
    porta: Annotated[int, typer.Option("--porta", help="Porta local.")] = 8000,
) -> None:
    """Monta o site e o abre em um endereço local, para conferência."""
    _construir(dados, destino)
    pedidos = partial(SimpleHTTPRequestHandler, directory=str(destino))
    with ThreadingHTTPServer(("127.0.0.1", porta), pedidos) as servidor:
        typer.echo(f"Painel em http://localhost:{porta} (Ctrl+C encerra).")
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            typer.echo("Encerrado.")


def _construir(dados: Path, destino: Path) -> None:
    try:
        construir(SITE, Pastas(dados), destino)
    except (ErroPublicacao, ErroArquivo) as erro:
        _falhar(str(erro))


def _falhar(mensagem: str) -> NoReturn:
    typer.echo(mensagem, err=True)
    raise typer.Exit(1)
