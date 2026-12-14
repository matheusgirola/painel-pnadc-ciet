import json
import re
from pathlib import Path

import pytest
from typer.testing import CliRunner

from painel_pnadc import textos
from painel_pnadc.catalogo import INDICADORES, FonteSidra
from painel_pnadc.cli import app
from painel_pnadc.nota import em_markdown, montar

RAIZ = Path(__file__).parents[1]


@pytest.fixture(scope="module")
def nota():
    return montar()


def test_todo_indicador_do_catalogo_tem_texto_e_vice_versa():
    assert list(textos.INDICADORES) == [i.id for i in INDICADORES]


def test_nota_traz_a_fonte_de_cada_periodicidade(nota):
    por_id = {i["id"]: i for i in nota["indicadores"]}
    for indicador in INDICADORES:
        fontes = {f["periodicidade"]: f for f in por_id[indicador.id]["fontes"]}
        for periodicidade in ("trimestral", "anual"):
            fonte = indicador.fonte(periodicidade)
            assert (periodicidade in fontes) == (fonte is not None)
            if isinstance(fonte, FonteSidra):
                assert fontes[periodicidade]["tabela"] == fonte.tabela
                assert fontes[periodicidade]["url"].endswith(fonte.tabela)


def test_lacunas_declaradas_chegam_ao_leitor(nota):
    por_id = {i["id"]: i for i in nota["indicadores"]}
    trimestral = por_id["rendimento_habitual"]["fontes"][0]
    assert "5436" in trimestral["lacunas"][0]
    anual = por_id["subutilizacao"]["fontes"][1]
    assert "2015" in anual["lacunas"][0]


def test_unidade_da_formula_combina_com_o_catalogo():
    sinal = {"%": "em %", "R$": "em R$", "índice": "índice de 0 a 1"}
    for indicador in INDICADORES:
        resultado = textos.INDICADORES[indicador.id].formula.resultado
        assert sinal[indicador.unidade] in resultado, indicador.id


def test_toda_referencia_e_citada_e_toda_citacao_existe():
    citadas = {
        c.referencia
        for item in (*textos.INDICADORES.values(), *textos.SECOES)
        for c in item.citacoes
    }
    assert citadas == set(textos.REFERENCIAS)


def test_chamadas_nao_se_confundem():
    chamadas = [r.chamada for r in textos.REFERENCIAS.values()]
    assert len(chamadas) == len(set(chamadas))


def test_todo_indicador_tem_limitacao_leitura_e_citacao():
    for id_, texto in textos.INDICADORES.items():
        assert texto.limitacoes, id_
        assert texto.leitura, id_
        assert texto.citacoes, id_
        assert texto.variaveis, id_


def test_textos_sem_marcador_ou_espaco_sobrando(nota):
    corpo = json.dumps(nota, ensure_ascii=False)
    assert "{" + "cv_alerta" not in corpo
    assert "  " not in corpo
    assert not re.search(r"\s[.,;]", corpo)


def test_limiar_de_cv_vem_do_codigo(nota):
    precisao = next(s for s in nota["secoes"] if s["id"] == "precisao")
    assert "CV de 15% ou mais" in precisao["paragrafos"][0]
    valores = {p["parametro"]: p["valor"] for p in nota["parametros"]}
    assert valores["Sinal de atenção no CV"] == "CV de 15% ou mais"
    assert valores["Sombreado da pandemia, trimestral"] == (
        "2º trimestre de 2020 a 1º trimestre de 2022"
    )


def test_exemplo_da_margem_de_erro_esta_certo():
    margem = 10.0 * 8 / 100 * 1.96
    assert round(margem, 1) == 1.6
    assert (round(10 - margem, 1), round(10 + margem, 1)) == (8.4, 11.6)


def test_comando_grava_a_nota(tmp_path):
    destino = tmp_path / "nota.md"
    resultado = CliRunner().invoke(app, ["nota", "--destino", str(destino)])
    assert resultado.exit_code == 0
    assert destino.read_text(encoding="utf-8") == em_markdown()


def test_nota_versionada_esta_em_dia():
    versionada = (RAIZ / "docs" / "nota_metodologica.md").read_text(encoding="utf-8")
    assert versionada == em_markdown(), "rode `uv run painel nota`"
