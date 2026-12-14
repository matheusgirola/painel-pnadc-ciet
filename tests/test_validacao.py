"""Cada regra tem um caso que deve falhar; o conjunto sadio não pode acusar nada."""

import pytest

from painel_pnadc.armazenamento import ler_csv
from painel_pnadc.atualizacao import Pastas, baixar
from painel_pnadc.modelos import Observacao
from painel_pnadc.periodos import PERIODICIDADES
from painel_pnadc.validacao import validar


@pytest.fixture
def baixado(api, cliente, tmp_path):
    def _baixar(periodicidade="trimestral"):
        return baixar(cliente, periodicidade, Pastas(tmp_path))

    return _baixar


def mensagens(problemas, gravidade):
    return [f"{p.indicador}: {p.mensagem}" for p in problemas if p.gravidade == gravidade]


def trocar(serie, sigla, periodo, valor, cv=4.2):
    serie.dados[(sigla, periodo)] = Observacao(valor, cv)


@pytest.mark.parametrize("periodicidade", PERIODICIDADES)
def test_conjunto_sadio_passa(baixado, periodicidade):
    assert validar(baixado(periodicidade), periodicidade) == []


@pytest.mark.parametrize("periodicidade", PERIODICIDADES)
def test_dados_versionados_passam(raiz, periodicidade):
    caminho = Pastas(raiz / "dados").csv(periodicidade)
    assert validar(ler_csv(caminho), periodicidade) == []


def test_acusa_indicador_ausente(baixado):
    dados = baixado()
    del dados["desalento"]
    assert mensagens(validar(dados, "trimestral"), "erro") == ["desalento: série ausente ou vazia"]


def test_acusa_uf_ausente(baixado):
    dados = baixado()
    serie = dados["desalento"]
    serie.dados = {k: v for k, v in serie.dados.items() if k[0] != "PI"}
    erros = mensagens(validar(dados, "trimestral"), "erro")
    assert "desalento: faltam territórios: PI" in erros


def test_acusa_lacuna_nao_declarada(baixado):
    dados = baixado()
    serie = dados["informalidade"]
    serie.dados = {k: v for k, v in serie.dados.items() if k[1] != "202002"}
    erros = mensagens(validar(dados, "trimestral"), "erro")
    assert len(erros) == 1
    assert "sem valor em 202002 para 29" in erros[0]


def test_acusa_lacuna_declarada_que_a_fonte_passou_a_publicar(baixado):
    dados = baixado()
    trocar(dados["rendimento_habitual"], "PI", "202101", 2122.0)
    erros = mensagens(validar(dados, "trimestral"), "erro")
    assert any("202101 é lacuna declarada" in e for e in erros)


def test_acusa_dado_antes_do_inicio(baixado):
    dados = baixado()
    trocar(dados["informalidade"], "PI", "201503", 50.0)
    assert any("antes do início" in e for e in mensagens(validar(dados, "trimestral"), "erro"))


def test_acusa_cv_ausente(baixado):
    dados = baixado()
    trocar(dados["desalento"], "PI", "202603", 20.0, cv=None)
    assert any("sem CV em 202603" in e for e in mensagens(validar(dados, "trimestral"), "erro"))


@pytest.mark.parametrize(
    ("indicador", "valor"),
    [("desalento", 120.0), ("rendimento_habitual", 0.0), ("gini_domiciliar", 49.3)],
)
def test_acusa_valor_fora_da_faixa(baixado, indicador, valor):
    dados = baixado("anual")
    trocar(dados[indicador], "PI", "2025", valor)
    assert any("fora da faixa" in e for e in mensagens(validar(dados, "anual"), "erro"))


def test_acusa_taxas_incoerentes_entre_si(baixado):
    dados = baixado()
    trocar(dados["desocupacao"], "PI", "202603", 10.4)
    erros = mensagens(validar(dados, "trimestral"), "erro")
    assert erros == [
        "desocupacao: incoerente com nível da ocupação e participação em PI 202603",
    ]


def test_acusa_periodo_que_sumiu(api, baixado):
    anterior = baixado()
    api.fim["trimestral"] = "202602"
    erros = mensagens(validar(baixado(), "trimestral", anterior), "erro")
    assert any("períodos sumiram: 202603" in e for e in erros)


def test_mudanca_de_base_de_precos_passa(baixado):
    anterior, novo = baixado(), baixado()
    serie = novo["rendimento_habitual"]
    for chave, obs in serie.dados.items():
        serie.dados[chave] = Observacao(round(obs.valor * 1.012), obs.cv)
    assert validar(novo, "trimestral", anterior) == []


def test_alerta_mudanca_de_base_absurda(baixado):
    anterior, novo = baixado(), baixado()
    serie = novo["rendimento_habitual"]
    for chave, obs in serie.dados.items():
        serie.dados[chave] = Observacao(obs.valor * 2, obs.cv)
    assert any(
        "fator de 2.000" in a for a in mensagens(validar(novo, "trimestral", anterior), "alerta")
    )


def test_alerta_revisao_ampla_de_taxa(baixado):
    anterior, novo = baixado(), baixado()
    serie = novo["desalento"]
    for chave, obs in serie.dados.items():
        serie.dados[chave] = Observacao(obs.valor + 0.1, obs.cv)
    assert mensagens(validar(novo, "trimestral", anterior), "alerta") == [
        "desalento: o IBGE revisou 100% dos valores já publicados"
    ]


def test_alerta_salto_so_em_periodo_novo(api, baixado):
    anterior = baixado()
    api.fim["trimestral"] = "202604"
    novo = baixado()
    trocar(novo["desalento"], "PI", "202604", 60.0)
    alertas = mensagens(validar(novo, "trimestral", anterior), "alerta")
    assert alertas == ["desalento: variação sem precedente em 202604: PI"]
    assert validar(novo, "trimestral", novo) == []
