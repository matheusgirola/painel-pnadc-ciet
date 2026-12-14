"""Catálogo de indicadores: a fonte única para baixar, validar, publicar e documentar.

Acrescentar um indicador é acrescentar um ``Indicador`` aqui e a nota correspondente em
``textos.py``. Nenhum outro módulo conhece tabelas do SIDRA.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from painel_pnadc.periodos import Periodicidade, grade

Unidade = Literal["%", "R$", "índice"]


@dataclass(frozen=True, slots=True)
class Lacuna:
    """Períodos que a fonte não publica, com o motivo mostrado ao leitor."""

    periodos: tuple[str, ...]
    motivo: str


@dataclass(frozen=True, slots=True)
class FonteSidra:
    tabela: str
    variavel: str
    variavel_cv: str
    # Nome da variável no SIDRA. Se o IBGE reaproveitar o código, a leitura para.
    nome_variavel: str
    inicio: str
    # (classificação, categoria): nas tabelas abertas por sexo ou classe, fixa o total.
    categoria: tuple[str, str] | None = None
    lacunas: tuple[Lacuna, ...] = ()

    @property
    def url(self) -> str:
        return f"https://sidra.ibge.gov.br/tabela/{self.tabela}"

    @property
    def descricao(self) -> str:
        return f"IBGE, PNAD Contínua, tabela SIDRA {self.tabela}"


@dataclass(frozen=True, slots=True)
class FonteLocal:
    """Agregado calculado dos microdados fora do GitHub, entregue em ``dados/locais/``."""

    arquivo: str
    descricao: str
    inicio: str
    lacunas: tuple[Lacuna, ...] = ()
    url: str | None = None


Fonte = FonteSidra | FonteLocal


@dataclass(frozen=True, slots=True)
class Indicador:
    id: str
    nome: str
    unidade: Unidade
    casas: int
    trimestral: Fonte | None = None
    anual: Fonte | None = None

    def fonte(self, periodicidade: Periodicidade) -> Fonte | None:
        return self.trimestral if periodicidade == "trimestral" else self.anual

    @property
    def monetario(self) -> bool:
        return self.unidade == "R$"


PANDEMIA_TRIMESTRAL = tuple(grade("202002", "202201"))
# Anos em que o IBGE acumulou quintas visitas no lugar das primeiras.
PANDEMIA_ANUAL = ("2020", "2021", "2022")
# A partir deste coeficiente de variação (%), o valor recebe sinal de atenção.
CV_ALERTA = 15.0

_LACUNA_RENDIMENTO = Lacuna(
    PANDEMIA_TRIMESTRAL,
    "A tabela 5436 do IBGE não publica o rendimento do 2º trimestre de 2020 ao "
    "1º trimestre de 2022, período em que a pandemia afetou a coleta. "
    "O painel mantém a omissão.",
)
_LACUNA_SUBUTILIZACAO = Lacuna(
    ("2015",),
    "A tabela 4677 do IBGE não traz o ano de 2015 para este indicador.",
)

_DESOCUPACAO = "Taxa de desocupação, na semana de referência, das pessoas de 14 anos ou mais"
_INFORMALIDADE = "Taxa de informalidade das pessoas de 14 anos ou mais de idade ocupadas"
_DESALENTO = "Percentual de pessoas desalentadas na população de 14 anos ou mais de idade"
_RENDIMENTO = (
    "Rendimento médio mensal real das pessoas de 14 anos ou mais de idade ocupadas na semana "
    "de referência com rendimento de trabalho, habitualmente recebido em todos os trabalhos"
)
_PARTICIPACAO = "Taxa de participação na força de trabalho, na semana de referência"
_NIVEL = "Nível da ocupação, na semana de referência"
_SUBUTILIZACAO = "Taxa composta de subutilização da força de trabalho"
_PREVIDENCIA = "Percentual de pessoas contribuintes de instituto de previdência"

INDICADORES: tuple[Indicador, ...] = (
    Indicador(
        id="desocupacao",
        nome="Taxa de desocupação",
        unidade="%",
        casas=1,
        trimestral=FonteSidra("4099", "4099", "4103", _DESOCUPACAO, "201201"),
        anual=FonteSidra("4562", "4099", "4103", _DESOCUPACAO, "2012"),
    ),
    Indicador(
        id="informalidade",
        nome="Taxa de informalidade",
        unidade="%",
        casas=1,
        trimestral=FonteSidra("8529", "12466", "12467", _INFORMALIDADE, "201504"),
        anual=FonteSidra("4708", "12466", "12467", _INFORMALIDADE, "2016"),
    ),
    Indicador(
        id="desalento",
        nome="Taxa de desalento",
        unidade="%",
        casas=1,
        trimestral=FonteSidra("6813", "9869", "9870", _DESALENTO, "201201"),
        anual=FonteSidra("4679", "9869", "9870", _DESALENTO, "2012"),
    ),
    Indicador(
        id="rendimento_habitual",
        nome="Rendimento médio real habitual de todos os trabalhos",
        unidade="R$",
        casas=0,
        # A 6472 publica o rendimento também na pandemia. A 5436 foi escolhida de
        # propósito: a omissão é decisão do IBGE e o painel a preserva.
        trimestral=FonteSidra(
            "5436",
            "5933",
            "5941",
            _RENDIMENTO,
            "201201",
            categoria=("2", "6794"),
            lacunas=(_LACUNA_RENDIMENTO,),
        ),
        anual=FonteSidra("4660", "5933", "5941", _RENDIMENTO, "2012"),
    ),
    Indicador(
        id="rendimento_per_capita",
        nome="Rendimento médio real domiciliar per capita",
        unidade="R$",
        casas=0,
        anual=FonteSidra(
            "7533",
            "10816",
            "10817",
            "Rendimento médio mensal real domiciliar per capita, a preços médios do último ano",
            "2012",
            categoria=("1019", "49243"),
        ),
    ),
    Indicador(
        id="gini_domiciliar",
        nome="Índice de Gini do rendimento domiciliar per capita",
        unidade="índice",
        casas=3,
        anual=FonteSidra(
            "7435",
            "10681",
            "10682",
            "Índice de Gini do rendimento domiciliar per capita",
            "2012",
        ),
    ),
    Indicador(
        id="gini_trabalho",
        nome="Índice de Gini do rendimento do trabalho",
        unidade="índice",
        casas=3,
        anual=FonteSidra(
            "7453",
            "10806",
            "10807",
            "Índice de Gini do rendimento médio mensal real das pessoas de 14 anos ou mais",
            "2012",
        ),
    ),
    Indicador(
        id="participacao",
        nome="Taxa de participação na força de trabalho",
        unidade="%",
        casas=1,
        # A 4093 também traz esta taxa, mas com "..." para Nordeste e UFs na pandemia.
        trimestral=FonteSidra("6461", "4096", "4100", _PARTICIPACAO, "201201"),
        anual=FonteSidra("4359", "4096", "4100", _PARTICIPACAO, "2012"),
    ),
    Indicador(
        id="nivel_ocupacao",
        nome="Nível da ocupação",
        unidade="%",
        casas=1,
        trimestral=FonteSidra("6466", "4097", "4101", _NIVEL, "201201"),
        anual=FonteSidra("4363", "4097", "4101", _NIVEL, "2012"),
    ),
    Indicador(
        id="subutilizacao",
        nome="Taxa composta de subutilização da força de trabalho",
        unidade="%",
        casas=1,
        trimestral=FonteSidra("4099", "4118", "4119", _SUBUTILIZACAO, "201201"),
        anual=FonteSidra(
            "4677", "4118", "4119", _SUBUTILIZACAO, "2012", lacunas=(_LACUNA_SUBUTILIZACAO,)
        ),
    ),
    Indicador(
        id="previdencia",
        nome="Contribuição para a previdência entre os ocupados",
        unidade="%",
        casas=1,
        trimestral=FonteSidra("6460", "8463", "8464", _PREVIDENCIA, "201201"),
        anual=FonteSidra("4358", "8463", "8464", _PREVIDENCIA, "2012"),
    ),
)

POR_ID: dict[str, Indicador] = {i.id: i for i in INDICADORES}


def indicadores_de(periodicidade: Periodicidade) -> list[tuple[Indicador, Fonte]]:
    """Indicadores publicados na periodicidade, com a fonte de cada um."""
    return [(i, f) for i in INDICADORES if (f := i.fonte(periodicidade)) is not None]


def tabelas_sidra() -> list[str]:
    """Tabelas consultadas, sem repetição e em ordem numérica."""
    tabelas = {
        fonte.tabela
        for indicador in INDICADORES
        for fonte in (indicador.trimestral, indicador.anual)
        if isinstance(fonte, FonteSidra)
    }
    return sorted(tabelas, key=int)
