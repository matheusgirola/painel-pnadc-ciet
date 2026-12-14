from datetime import UTC, datetime, timedelta

import pytest
from typer.testing import CliRunner

from painel_pnadc.armazenamento import ler_csv, ler_manifesto
from painel_pnadc.atualizacao import Pastas, atualizar
from painel_pnadc.cli import app

HOJE = datetime(2026, 12, 18, 18, tzinfo=UTC)


@pytest.fixture
def pastas(tmp_path):
    return Pastas(tmp_path / "dados")


def conteudo(pastas):
    return {p.name: p.read_bytes() for p in sorted(pastas.dados.iterdir())}


def sem_piaui(corpo):
    for variavel in corpo:
        resultado = variavel["resultados"][0]
        resultado["series"] = [s for s in resultado["series"] if s["localidade"]["id"] != "22"]


def somar_um(corpo):
    for serie in corpo[0]["resultados"][0]["series"]:
        serie["serie"] = {p: f"{float(v) + 1:.1f}" for p, v in serie["serie"].items()}


def test_primeira_carga_grava_tudo(api, cliente, pastas):
    resultado = atualizar(cliente, pastas, agora=HOJE)
    assert resultado.gravou
    assert resultado.problemas == []
    assert set(conteudo(pastas)) == {"anual.csv", "manifesto.json", "trimestral.csv"}
    assert len(ler_csv(pastas.csv("anual"))) == 11
    assert ler_manifesto(pastas.manifesto).tabelas["5436"].ultimo_periodo == "202603"


def test_sem_novidade_nao_baixa_nem_grava(api, cliente, pastas):
    atualizar(cliente, pastas, agora=HOJE)
    antes, downloads = conteudo(pastas), api.downloads
    resultado = atualizar(cliente, pastas, agora=HOJE + timedelta(days=7))
    assert not resultado.mudou_na_fonte
    assert not resultado.gravou
    assert api.downloads == downloads
    assert conteudo(pastas) == antes


def test_registra_verificacao_a_cada_30_dias(api, cliente, pastas):
    atualizar(cliente, pastas, agora=HOJE)
    depois = HOJE + timedelta(days=30)
    assert atualizar(cliente, pastas, agora=depois).gravou
    manifesto = ler_manifesto(pastas.manifesto)
    assert (manifesto.verificado_em, manifesto.atualizado_em) == (depois, HOJE)


def test_divulgacao_nova_substitui_a_serie(api, cliente, pastas):
    atualizar(cliente, pastas, agora=HOJE)
    api.fim["trimestral"], api.modificacao = "202604", "19/02/2027"
    assert atualizar(cliente, pastas, agora=HOJE).gravou
    assert ler_csv(pastas.csv("trimestral"))["desalento"].ultimo_periodo == "202604"


def test_uf_ausente_mantem_a_versao_anterior(api, cliente, pastas):
    atualizar(cliente, pastas, agora=HOJE)
    antes = conteudo(pastas)
    api.modificacao = "19/02/2027"
    api.estragar("desalento", "trimestral", sem_piaui)
    resultado = atualizar(cliente, pastas, agora=HOJE, aceitar_revisao=True)
    assert not resultado.gravou
    assert any(p.gravidade == "erro" for p in resultado.problemas)
    assert conteudo(pastas) == antes


def test_revisao_ampla_espera_liberacao(api, cliente, pastas):
    atualizar(cliente, pastas, agora=HOJE)
    antes = conteudo(pastas)
    api.modificacao = "19/02/2027"
    api.estragar("desalento", "trimestral", somar_um)
    assert not atualizar(cliente, pastas, agora=HOJE).gravou
    assert conteudo(pastas) == antes
    assert atualizar(cliente, pastas, agora=HOJE, aceitar_revisao=True).gravou
    assert conteudo(pastas) != antes


def test_cli_atualiza_e_verifica(api, pastas):
    dados = ["--dados", str(pastas.dados)]
    executar = CliRunner().invoke
    assert "4099: até 202603" in executar(app, ["verificar", *dados]).output
    primeira = executar(app, ["atualizar", *dados])
    assert (primeira.exit_code, "Dados atualizados" in primeira.output) == (0, True)
    assert "Sem novidade" in executar(app, ["atualizar", *dados]).output
    assert "Nenhuma tabela mudou" in executar(app, ["verificar", *dados]).output


def test_cli_sai_com_erro_quando_barra(api, pastas):
    api.estragar("desalento", "anual", sem_piaui)
    resultado = CliRunner().invoke(app, ["atualizar", "--dados", str(pastas.dados)])
    assert resultado.exit_code == 1
    assert "versão anterior foi mantida" in resultado.output


def test_cli_sai_com_erro_se_o_sidra_mudar_de_formato(api, pastas):
    api.estragar("desalento", "anual", lambda corpo: corpo.pop())
    assert CliRunner().invoke(app, ["atualizar", "--dados", str(pastas.dados)]).exit_code == 1
