"""Baixa, valida e só então substitui os dados versionados."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

from painel_pnadc.armazenamento import (
    Manifesto,
    VersaoTabela,
    conjunto_para_csv,
    gravar_manifesto,
    gravar_texto,
    ler_csv,
    ler_manifesto,
)
from painel_pnadc.catalogo import FonteSidra, indicadores_de, tabelas_sidra
from painel_pnadc.fontes_locais import ler_fonte_local
from painel_pnadc.modelos import Conjunto
from painel_pnadc.periodos import PERIODICIDADES, Periodicidade
from painel_pnadc.sidra.cliente import ClienteSidra
from painel_pnadc.sidra.leitor import ler_serie
from painel_pnadc.validacao import Problema, validar

# O GitHub desativa agendamentos de repositório público sem atividade por 60 dias, e as
# divulgações trimestrais distam ~90. Registrar a verificação a cada 30 mantém o robô vivo.
INTERVALO_REGISTRO = timedelta(days=30)


@dataclass(frozen=True, slots=True)
class Pastas:
    """Onde ficam os dados versionados."""

    dados: Path

    def csv(self, periodicidade: Periodicidade) -> Path:
        return self.dados / f"{periodicidade}.csv"

    @property
    def manifesto(self) -> Path:
        return self.dados / "manifesto.json"

    @property
    def locais(self) -> Path:
        return self.dados / "locais"


@dataclass(slots=True)
class Resultado:
    mudou_na_fonte: bool
    gravou: bool = False
    problemas: list[Problema] = field(default_factory=list)


def consultar_versoes(cliente: ClienteSidra) -> dict[str, VersaoTabela]:
    versoes = {}
    for tabela in tabelas_sidra():
        versao = cliente.versao(tabela)
        versoes[tabela] = VersaoTabela(
            modificacao=versao.modificacao, ultimo_periodo=versao.ultimo_periodo
        )
    return versoes


def tabelas_alteradas(manifesto: Manifesto | None, versoes: dict[str, VersaoTabela]) -> list[str]:
    antigas = manifesto.tabelas if manifesto else {}
    return [t for t, versao in versoes.items() if antigas.get(t) != versao]


def baixar(cliente: ClienteSidra, periodicidade: Periodicidade, pastas: Pastas) -> Conjunto:
    """Série inteira de cada indicador.

    Nunca só o período novo: cada divulgação muda o preço de referência dos valores em
    reais, e emendar o último trimestre misturaria bases.
    """
    conjunto: Conjunto = {}
    for indicador, fonte in indicadores_de(periodicidade):
        if isinstance(fonte, FonteSidra):
            conjunto[indicador.id] = ler_serie(indicador, fonte, cliente.serie(fonte))
        else:
            conjunto[indicador.id] = ler_fonte_local(indicador, fonte, pastas.locais)
    return conjunto


def atualizar(
    cliente: ClienteSidra,
    pastas: Pastas,
    *,
    forcar: bool = False,
    aceitar_revisao: bool = False,
    agora: datetime | None = None,
) -> Resultado:
    """Substitui os dados se a fonte mudou e tudo passou na validação.

    Com qualquer problema, nada é gravado: o painel continua com a versão anterior.
    """
    agora = (agora or datetime.now(UTC)).replace(microsecond=0)
    manifesto = ler_manifesto(pastas.manifesto)
    versoes = consultar_versoes(cliente)

    if manifesto and not forcar and not tabelas_alteradas(manifesto, versoes):
        gravou = agora - manifesto.verificado_em >= INTERVALO_REGISTRO
        if gravou:
            gravar_manifesto(
                pastas.manifesto, manifesto.model_copy(update={"verificado_em": agora})
            )
        return Resultado(mudou_na_fonte=False, gravou=gravou)

    textos: dict[Periodicidade, str] = {}
    problemas: list[Problema] = []
    for periodicidade in PERIODICIDADES:
        caminho = pastas.csv(periodicidade)
        anterior = ler_csv(caminho) if caminho.exists() else None
        novo = baixar(cliente, periodicidade, pastas)
        problemas += validar(novo, periodicidade, anterior)
        textos[periodicidade] = conjunto_para_csv(novo, periodicidade)

    bloqueios = [p for p in problemas if p.gravidade == "erro" or not aceitar_revisao]
    if bloqueios:
        return Resultado(mudou_na_fonte=True, problemas=problemas)

    for periodicidade, texto in textos.items():
        gravar_texto(pastas.csv(periodicidade), texto)
    gravar_manifesto(
        pastas.manifesto,
        Manifesto(verificado_em=agora, atualizado_em=agora, tabelas=versoes),
    )
    return Resultado(mudou_na_fonte=True, gravou=True, problemas=problemas)
