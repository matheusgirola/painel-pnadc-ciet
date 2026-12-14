import csv
import json

import pytest
from typer.testing import CliRunner

from painel_pnadc import cli
from painel_pnadc.armazenamento import ler_csv
from painel_pnadc.atualizacao import Pastas
from painel_pnadc.catalogo import PANDEMIA_TRIMESTRAL, POR_ID, indicadores_de
from painel_pnadc.modelos import Observacao, Serie
from painel_pnadc.periodos import PERIODICIDADES, rotulo_curto
from painel_pnadc.publicar import (
    MARCA,
    ErroPublicacao,
    construir,
    csv_para_planilha,
    montar_aba,
)


@pytest.fixture(scope="module")
def abas(request):
    dados = request.config.rootpath / "dados"
    return {p: montar_aba(ler_csv(dados / f"{p}.csv"), p, "2026-12-14") for p in PERIODICIDADES}


def _indicador(aba, id_indicador):
    return next(i for i in aba["indicadores"] if i["id"] == id_indicador)


@pytest.mark.parametrize("periodicidade", PERIODICIDADES)
def test_toda_aba_traz_ranking_completo_e_series_alinhadas(abas, periodicidade):
    aba = abas[periodicidade]
    assert [i["id"] for i in aba["indicadores"]] == [i.id for i, _ in indicadores_de(periodicidade)]
    for indicador in aba["indicadores"]:
        valores = [linha["valor"] for linha in indicador["ranking"]]
        assert len(valores) == 27
        assert valores == sorted(valores, reverse=True)
        assert {r["sigla"] for r in indicador["referencias"]} == {"BR", "NE"}
        assert list(indicador["series"]) == ["PI", "NE", "BR"]
        for serie in indicador["series"].values():
            assert len(serie["valores"]) == len(serie["cvs"]) == len(indicador["periodos"])
            assert serie["valores"][-1] is not None


@pytest.mark.parametrize(
    ("periodicidade", "id_indicador", "curto", "valor"),
    [
        ("trimestral", "desocupacao", "3T2026", 6.8),
        ("trimestral", "informalidade", "3T2026", 49.6),
        ("trimestral", "desalento", "3T2026", 6.0),
        ("trimestral", "rendimento_habitual", "3T2026", 2677),
        ("anual", "desocupacao", "2025", 9.3),
        ("anual", "informalidade", "2025", 52.6),
        ("anual", "rendimento_habitual", "2025", 2561),
        ("anual", "rendimento_per_capita", "2025", 1534),
        ("anual", "gini_domiciliar", "2025", 0.508),
        ("anual", "gini_trabalho", "2025", 0.546),
    ],
)
def test_valores_do_piaui_conferidos_no_sidra(abas, periodicidade, id_indicador, curto, valor):
    """Só vale enquanto o CSV for o desta divulgação: depois dela, o teste se dispensa."""
    indicador = _indicador(abas[periodicidade], id_indicador)
    if indicador["ultimo"]["curto"] != curto:
        pytest.skip("os dados já são de uma divulgação posterior")
    assert indicador["cartoes"][0]["sigla"] == "PI"
    assert indicador["cartoes"][0]["valor"] == valor


def test_lacuna_da_pandemia_chega_vazia_ao_grafico(abas):
    rendimento = _indicador(abas["trimestral"], "rendimento_habitual")
    vazios = [
        p["curto"]
        for p, valor in zip(
            rendimento["periodos"], rendimento["series"]["PI"]["valores"], strict=True
        )
        if valor is None
    ]
    assert vazios == [rotulo_curto(p) for p in PANDEMIA_TRIMESTRAL]
    assert "5436" in rendimento["lacunas"][0]
    faixa = rendimento["pandemia"]
    assert rendimento["periodos"][faixa["inicio"]]["curto"] == "2T2020"
    assert rendimento["periodos"][faixa["fim"]]["curto"] == "1T2022"


def test_outros_indicadores_seguem_continuos_na_pandemia(abas):
    desocupacao = _indicador(abas["trimestral"], "desocupacao")
    assert None not in desocupacao["series"]["PI"]["valores"]
    assert desocupacao["pandemia"] is not None
    assert desocupacao["lacunas"] == []


def test_so_rendimento_informa_precos(abas):
    com_precos = {i["id"] for i in abas["anual"]["indicadores"] if i["precos"]}
    assert com_precos == {"rendimento_habitual", "rendimento_per_capita"}
    trimestral = _indicador(abas["trimestral"], "rendimento_habitual")
    assert trimestral["ultimo"]["rotulo"] in trimestral["precos"]


def _conjunto_minimo():
    """Só o Piauí, só no primeiro ano de cada série."""
    return {
        i.id: Serie(i.id, {("PI", fonte.inicio): Observacao(10.0, 15.0)})
        for i, fonte in indicadores_de("anual")
    }


def test_serie_curta_sem_pandemia_nem_ano_anterior():
    indicador = _indicador(montar_aba(_conjunto_minimo(), "anual", "2026-12-14"), "desocupacao")
    assert indicador["pandemia"] is None
    piaui, nordeste, _ = indicador["cartoes"]
    assert piaui["antes"] == {"curto": "2011", "valor": None}
    assert piaui["alerta"] is True  # CV igual ao limite já conta
    assert nordeste["valor"] is None
    assert nordeste["alerta"] is False


def test_sem_piaui_nao_ha_posicao():
    conjunto = _conjunto_minimo()
    conjunto["desocupacao"] = Serie("desocupacao", {("CE", "2012"): Observacao(9.0, None)})
    indicador = _indicador(montar_aba(conjunto, "anual", "2026-12-14"), "desocupacao")
    assert indicador["posicao_piaui"] is None


def test_indicador_sem_dados_impede_a_publicacao():
    with pytest.raises(ErroPublicacao, match="sem dados de desocupacao"):
        montar_aba({}, "anual", "2026-12-14")


def test_csv_para_planilha_usa_formato_brasileiro():
    serie = Serie(
        "gini_domiciliar",
        {("PI", "2025"): Observacao(0.508, 5.5), ("BR", "2025"): Observacao(0.511, None)},
    )
    texto = csv_para_planilha(POR_ID["gini_domiciliar"], serie)
    assert texto.startswith("﻿")
    linhas = list(csv.reader(texto[1:].splitlines(), delimiter=";"))
    assert linhas == [
        ["periodo", "sigla", "territorio", "valor (índice)", "cv (%)"],
        ["2025", "BR", "Brasil", "0,511", ""],
        ["2025", "PI", "Piauí", "0,508", "5,5"],
    ]


def test_construir_monta_o_site_e_refaz_sem_sobras(raiz, tmp_path):
    destino = tmp_path / "_site"
    construir(raiz / "site", Pastas(raiz / "dados"), destino)
    (destino / "sobra.txt").write_text("x", encoding="utf-8")
    construir(raiz / "site", Pastas(raiz / "dados"), destino)
    assert not (destino / "sobra.txt").exists()
    assert (destino / "index.html").exists()
    assert (destino / "vendor" / "echarts.common.min.js").exists()
    for periodicidade in PERIODICIDADES:
        aba = json.loads((destino / "dados" / f"{periodicidade}.json").read_text("utf-8"))
        for indicador in aba["indicadores"]:
            assert (destino / "dados" / indicador["csv"]).exists()


def test_nunca_apaga_pasta_que_nao_gerou(raiz, tmp_path):
    alheio = tmp_path / "importante.txt"
    alheio.write_text("x", encoding="utf-8")
    with pytest.raises(ErroPublicacao, match="não gerou"):
        construir(raiz / "site", Pastas(raiz / "dados"), tmp_path)
    assert alheio.exists()


def test_dados_com_problema_mantem_o_site_anterior(raiz, tmp_path):
    destino = tmp_path / "_site"
    construir(raiz / "site", Pastas(raiz / "dados"), destino)
    with pytest.raises(ErroPublicacao, match="atualizar"):
        construir(raiz / "site", Pastas(tmp_path / "vazia"), destino)
    assert (destino / MARCA).exists()
    assert (destino / "index.html").exists()


def test_origem_sem_site(raiz, tmp_path):
    with pytest.raises(ErroPublicacao, match=r"index\.html"):
        construir(tmp_path, Pastas(raiz / "dados"), tmp_path / "_site")


def test_site_nao_busca_nada_fora_do_proprio_endereco(raiz):
    """Sem CDN: nenhum arquivo nosso carrega recurso de terceiros."""
    for nome in ("index.html", "css/painel.css", "js/painel.js", "js/grafico.js"):
        assert "https://" not in (raiz / "site" / nome).read_text(encoding="utf-8")


def test_comando_construir(raiz, tmp_path, monkeypatch):
    monkeypatch.chdir(raiz)
    destino = tmp_path / "_site"
    resultado = CliRunner().invoke(cli.app, ["construir", "--destino", str(destino)])
    assert resultado.exit_code == 0, resultado.output
    assert (destino / "index.html").exists()
    resultado = CliRunner().invoke(cli.app, ["construir", "--dados", str(tmp_path / "nada")])
    assert resultado.exit_code == 1


def test_comando_servir(raiz, tmp_path, monkeypatch):
    enderecos = []

    class ServidorFalso:
        def __init__(self, endereco, _pedidos):
            enderecos.append(endereco)

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

        def serve_forever(self):
            raise KeyboardInterrupt

    monkeypatch.chdir(raiz)
    monkeypatch.setattr(cli, "ThreadingHTTPServer", ServidorFalso)
    comando = ["servir", "--destino", str(tmp_path / "_site"), "--porta", "9001"]
    resultado = CliRunner().invoke(cli.app, comando)
    assert resultado.exit_code == 0, resultado.output
    assert enderecos == [("127.0.0.1", 9001)]  # só a própria máquina acessa
